import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))


class BuildTest(unittest.TestCase):
    def test_build_packs_every_file_with_forward_slash_paths(self):
        import build

        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "game"
            (src / "zscript" / "player").mkdir(parents=True)
            (src / "iwadinfo.txt").write_text("IWAD {}")
            (src / "zscript" / "player" / "a.zs").write_text("// a")
            out = build.build(src, Path(tmp) / "out" / "test.ipk3")
            with zipfile.ZipFile(out) as z:
                self.assertEqual(
                    sorted(z.namelist()),
                    ["iwadinfo.txt", "zscript/player/a.zs"],
                )



class AssetTest(unittest.TestCase):
    def test_palette_and_colormap_have_the_sizes_the_engine_expects(self):
        import gen_assets

        pal = gen_assets.palette()
        self.assertEqual(len(pal), 256)
        self.assertEqual(len(gen_assets.playpal(pal)), 14 * 768)
        self.assertEqual(len(gen_assets.colormap(pal)), 34 * 256)

    def test_png_is_a_valid_64_pixel_image(self):
        import gen_assets

        data = gen_assets.png(64, 64, gen_assets.grid((96, 96, 100), (60, 60, 64)))
        self.assertEqual(data[:8], b"\x89PNG\r\n\x1a\n")
        self.assertEqual(int.from_bytes(data[16:20], "big"), 64)
        self.assertEqual(int.from_bytes(data[20:24], "big"), 64)

    def test_main_writes_every_asset(self):
        import gen_assets

        with tempfile.TemporaryDirectory() as tmp:
            game = Path(tmp) / "game"
            gen_assets.main(game)
            self.assertTrue((game / "playpal.lmp").is_file())
            self.assertTrue((game / "colormap.lmp").is_file())
            for name in ("CXWALL", "CXFLOOR", "CXLEDGE", "CXCEIL"):
                self.assertTrue((game / "textures" / f"{name}.png").is_file())
            self.assertTrue((game / "graphics" / "CXARROW.png").is_file())
            for prefix in ("CXMS", "CXMB", "CXSG", "CXMG"):
                for frame in "ABCD":
                    data = (game / "sprites" / f"{prefix}{frame}0.png").read_bytes()
                    self.assertIn(b"grAb", data[:60])
            for name in ("cxboost", "cxdash", "cxmbr", "cxboom"):
                data = (game / "sounds" / f"{name}.wav").read_bytes()
                self.assertEqual(data[:4], b"RIFF")
                self.assertGreater(len(data), 5000)


class TestMapTest(unittest.TestCase):
    def test_textmap_has_one_room_and_five_stations(self):
        import make_testmap

        text = make_testmap.textmap()
        self.assertTrue(text.startswith('namespace = "zdoom";'))
        self.assertEqual(text.count("sector {"), 6)
        self.assertEqual(text.count("vertex {"), 24)
        self.assertEqual(text.count("linedef {"), 24)
        self.assertEqual(text.count("twosided = true;"), 20)
        self.assertEqual(text.count("thing {"), 1 + len(make_testmap.THINGS))

    def test_wad_holds_the_three_map_lumps_in_order(self):
        import make_testmap

        data = make_testmap.wad(
            [("TEST01", b""), ("TEXTMAP", b"abc"), ("ENDMAP", b"")]
        )
        self.assertEqual(data[:4], b"PWAD")
        count = int.from_bytes(data[4:8], "little")
        table = int.from_bytes(data[8:12], "little")
        self.assertEqual(count, 3)
        names = [
            data[table + i * 16 + 8 : table + i * 16 + 16].rstrip(b"\x00").decode()
            for i in range(3)
        ]
        self.assertEqual(names, ["TEST01", "TEXTMAP", "ENDMAP"])


class LevelKitTest(unittest.TestCase):
    def test_one_room_is_four_walls_and_two_rooms_share_one_line(self):
        import levelkit
        level = levelkit.Level()
        a = level.sector()
        level.fill(a, 0, 0, 128, 64)
        text = level.textmap((32, 32))
        self.assertEqual(text.count("linedef {"), 4)
        self.assertEqual(text.count("vertex {"), 4)
        level.fill(level.sector(floor=40), 128, 0, 192, 64)
        text = level.textmap((32, 32))
        self.assertEqual(text.count("linedef {"), 7)
        self.assertEqual(text.count("twosided = true"), 1)

    def test_a_slab_adds_a_control_room_with_the_3d_floor_special(self):
        import levelkit
        level = levelkit.Level()
        level.fill(level.sector(slabs=[(128, 144)]), 0, 0, 64, 64)
        text = level.textmap((32, 32))
        self.assertEqual(text.count("special = 160"), 1)
        self.assertEqual(text.count("sector {"), 2)

    def test_map_one_places_everything_inside_the_map(self):
        import make_e1m1
        level = make_e1m1.build()
        outside = [t for t in level.things if level.sector_at(t[1], t[2]) is None]
        self.assertEqual(outside, [])

    def test_map_two_builds_with_both_doors_and_the_lift(self):
        import make_e1m2
        level = make_e1m2.build()
        tags = {d["tag"] for d in level.sectors}
        self.assertTrue({make_e1m2.DOOR_IN, make_e1m2.DOOR_BLAST} <= tags)
        self.assertIn((make_e1m2.MARK_LIFT,), [t[6] for t in level.things if t[0] == make_e1m2.MARK])

    def test_map_three_builds_with_charges_the_heavy_and_the_pad(self):
        import make_e1m3
        level = make_e1m3.build()
        tags = {d["tag"] for d in level.sectors}
        self.assertTrue({make_e1m3.DOOR_BUNKER, make_e1m3.GATE_PAD} <= tags)
        kinds = [t[0] for t in level.things]
        self.assertEqual(kinds.count(make_e1m3.CHARGE), 3)
        self.assertEqual(kinds.count(make_e1m3.HEAVY), 1)
        self.assertIn(make_e1m3.HMAW, kinds)


if __name__ == "__main__":
    unittest.main()
