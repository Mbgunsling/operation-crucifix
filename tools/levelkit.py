"""A small level builder: paint rectangles of sectors on a grid, get a UDMF map.

Everything is axis-aligned and snapped to CELL units. Later fills paint over
earlier ones. Unpainted cells are solid rock outside the map.

Rooms over rooms use the engine's 3D floors: a sector may carry slabs, each a
(bottom, top) pair, which float inside it as solid floors.
"""
from make_testmap import wad

CELL = 32
SKY = "F_SKY1"


class Level:
    def __init__(self):
        self.sectors = []
        self.cells = {}
        self.things = []
        self.controls = []
        self.next_tag = 1
        self.split = {}            # cell -> (south-west sector, north-east sector), cut top-left to bottom-right
        self.soft_wall = None      # wall texture whose jutting corners are cut to slants

    def sector(self, floor=0, ceil=768, light=128, ftex="CXFLOOR", ctex=SKY,
               wall="CXWALL", side=None, slabs=(), slab_tex="CXCONC", slab_light=None, tag=0):
        """Define a kind of sector; fill() paints it. wall is its outer face,
        side is what its step faces and overhangs look like."""
        if slabs:
            tag = self.next_tag
            self.next_tag += 1
            for bottom, top in slabs:
                self.controls.append((tag, bottom, top, slab_tex, slab_light or light))
        self.sectors.append(dict(floor=floor, ceil=ceil, light=light, ftex=ftex, ctex=ctex,
                                 wall=wall, side=side or wall, tag=tag))
        return len(self.sectors) - 1

    def fill(self, sec, x1, y1, x2, y2):
        for v in (x1, y1, x2, y2):
            assert v % CELL == 0, f"{v} is not on the {CELL}-unit grid"
        for cx in range(x1 // CELL, x2 // CELL):
            for cy in range(y1 // CELL, y2 // CELL):
                self.cells[cx, cy] = sec

    def sector_at(self, x, y):
        return self.cells.get((int(x // CELL), int(y // CELL)))

    def thing(self, number, x, y, angle=0, height=0, tid=0, args=()):
        self.things.append((number, x, y, angle, height, tid, tuple(args)))

    # ---- output ----------------------------------------------------------

    def _edges(self):
        """Unit edges between cells of different sectors, as
        (x1, y1, x2, y2, front, back). The front sector is on the right."""
        edges = []
        cells = self.cells
        split = self.split
        xs = [c[0] for c in cells]
        ys = [c[1] for c in cells]
        for cx in range(min(xs) - 1, max(xs) + 2):
            for cy in range(min(ys) - 1, max(ys) + 2):
                here = cells.get((cx, cy))
                east = cells.get((cx + 1, cy))
                north = cells.get((cx, cy + 1))
                x, y = (cx + 1) * CELL, (cy + 1) * CELL
                cut = split.get((cx, cy))
                if cut:
                    # The diagonal itself. Heading south-east, the south-west half is on the right.
                    edges.append((x - CELL, y, x, y - CELL, cut[0], cut[1]))
                # A cut cell shows its north-east half to the east and north, its south-west half to the west and south.
                here_e = here_n = here
                if cut:
                    here_e = here_n = cut[1]
                if (cx + 1, cy) in split:
                    east = split[cx + 1, cy][0]
                if (cx, cy + 1) in split:
                    north = split[cx, cy + 1][0]
                if here_e != east:
                    here = here_e
                    # Vertical edge. Heading north, the east cell is on the right.
                    if east is not None:
                        edges.append((x, y - CELL, x, y, east, here))
                    else:
                        edges.append((x, y, x, y - CELL, here, None))
                here = here_n
                if here != north:
                    # Horizontal edge. Heading east, the south cell is on the right.
                    if here is not None:
                        edges.append((x - CELL, y, x, y, here, north))
                    else:
                        edges.append((x, y, x - CELL, y, north, None))
        return self._cut_corners(edges) if self.soft_wall else edges

    def _cut_corners(self, edges):
        """Where a block of forest wall sticks one corner out into open ground,
        replace the corner by a diagonal, so a stair-stepped edge becomes a
        straight slant that the player slides along."""
        cells, s = self.cells, self.sectors
        one_sided = {}
        for e in edges:
            if e[5] is None:
                one_sided[frozenset(((e[0], e[1]), (e[2], e[3])))] = e
        gone, added = set(), []
        cut_blocks, slants = set(), set()
        xs = [c[0] for c in cells]
        ys = [c[1] for c in cells]
        for vx in range(min(xs), max(xs) + 2):
            for vy in range(min(ys), max(ys) + 2):
                around = [(ox, oy) for ox in (-1, 0) for oy in (-1, 0)]
                empty = [o for o in around if (vx + o[0], vy + o[1]) not in cells]
                if len(empty) != 1:
                    continue
                ox, oy = empty[0]
                n1 = cells[vx + ox, vy - 1 - oy]            # across the wall block's horizontal edge
                n2 = cells[vx - 1 - ox, vy + oy]            # across its vertical edge
                if s[n1]["wall"] != self.soft_wall or s[n2]["wall"] != self.soft_wall:
                    continue
                V = (vx * CELL, vy * CELL)
                A = ((vx + (-1 if ox == -1 else 1)) * CELL, vy * CELL)
                B = (vx * CELL, (vy + (-1 if oy == -1 else 1)) * CELL)
                ka, kb = frozenset((A, V)), frozenset((V, B))
                block = (vx + ox, vy + oy)
                if (ka not in one_sided or kb not in one_sided or ka in gone or kb in gone
                        or block in cut_blocks or frozenset((A, B)) in slants):
                    continue
                cut_blocks.add(block)
                slants.add(frozenset((A, B)))
                gone |= {ka, kb}
                right_of = lambda p, q, r: (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0]) < 0
                p, q = (A, B) if right_of(A, B, V) else (B, A)
                added.append((p[0], p[1], q[0], q[1], n1, None))
                if n1 != n2:
                    mid = ((vx - 1 - ox + 0.5) * CELL, (vy + oy + 0.5) * CELL)      # inside n2
                    if right_of(V, B, mid):
                        added.append((V[0], V[1], B[0], B[1], n2, n1))
                    else:
                        added.append((B[0], B[1], V[0], V[1], n2, n1))
        keep = [e for e in edges if e[5] is not None or frozenset(((e[0], e[1]), (e[2], e[3]))) not in gone]
        return keep + added

    def _lines(self):
        """Join unit edges into long lines, never across a junction."""
        edges = self._edges()
        degree = {}
        for x1, y1, x2, y2, _f, _b in edges:
            degree[x1, y1] = degree.get((x1, y1), 0) + 1
            degree[x2, y2] = degree.get((x2, y2), 0) + 1
        starts = {}
        for e in edges:
            starts.setdefault((e[0], e[1]), []).append(e)
        used = set()
        lines = []
        for e in edges:
            if e in used:
                continue
            x1, y1, x2, y2, front, back = e
            dx, dy = x2 - x1, y2 - y1
            # Walk back to the start of this straight run.
            while degree[x1, y1] == 2:
                prev = (x1 - dx, y1 - dy, x1, y1, front, back)
                if prev in used or prev not in starts.get((x1 - dx, y1 - dy), []):
                    break
                x1, y1 = x1 - dx, y1 - dy
            x2, y2 = x1 + dx, y1 + dy
            used.add((x1, y1, x2, y2, front, back))
            while degree[x2, y2] == 2:
                nxt = (x2, y2, x2 + dx, y2 + dy, front, back)
                if nxt in used or nxt not in starts.get((x2, y2), []):
                    break
                used.add(nxt)
                x2, y2 = x2 + dx, y2 + dy
            lines.append((x1, y1, x2, y2, front, back))
        return lines

    def textmap(self, start, start_angle=0):
        out = ['namespace = "zdoom";']
        verts = {}

        def vertex(x, y):
            if (x, y) not in verts:
                verts[x, y] = len(verts)
            return verts[x, y]

        linedefs, sidedefs = [], []
        s = self.sectors

        def side(text):
            sidedefs.append(text)
            return len(sidedefs) - 1

        for x1, y1, x2, y2, front, back in self._lines():
            a, b = vertex(x1, y1), vertex(x2, y2)
            if back is None:
                f = side(f'sector = {front}; texturemiddle = "{s[front]["wall"]}";')
                linedefs.append(f"v1 = {a}; v2 = {b}; sidefront = {f}; blocking = true;")
                continue
            high = front if s[front]["floor"] >= s[back]["floor"] else back
            low = front if s[front]["ceil"] <= s[back]["ceil"] else back
            tex = f'texturebottom = "{s[high]["side"]}"; texturetop = "{s[low]["side"]}";'
            f = side(f"sector = {front}; {tex}")
            k = side(f"sector = {back}; {tex}")
            linedefs.append(f"v1 = {a}; v2 = {b}; sidefront = {f}; sideback = {k}; twosided = true;")

        sector_text = [
            f'heightfloor = {d["floor"]}; heightceiling = {d["ceil"]}; texturefloor = "{d["ftex"]}"; '
            f'textureceiling = "{d["ctex"]}"; lightlevel = {d["light"]};'
            + (f' id = {d["tag"]};' if d["tag"] else "")
            + ("".join(f" floorplane_{n} = {v:.10f};" for n, v in zip("abcd", d["plane"])) if d.get("plane") else "")
            for d in s
        ]
        # One small closed room far outside the map for every slab.
        for i, (tag, bottom, top, tex, light) in enumerate(self.controls):
            x, y = -2048 - i * 96, -2048
            sec = len(sector_text)
            sector_text.append(
                f'heightfloor = {bottom}; heightceiling = {top}; texturefloor = "{tex}"; '
                f'textureceiling = "{tex}"; lightlevel = {light};'
            )
            corners = [(x, y), (x, y + 64), (x + 64, y + 64), (x + 64, y)]
            for n in range(4):
                a, b = vertex(*corners[n]), vertex(*corners[(n + 1) % 4])
                f = side(f'sector = {sec}; texturemiddle = "{tex}";')
                special = f" special = 160; arg0 = {tag}; arg1 = 1; arg3 = 255;" if n == 0 else ""
                linedefs.append(f"v1 = {a}; v2 = {b}; sidefront = {f}; blocking = true;{special}")

        for (x, y), _i in sorted(verts.items(), key=lambda kv: kv[1]):
            out.append(f"vertex {{ x = {x}.0; y = {y}.0; }}")
        out += [f"linedef {{ {t} }}" for t in linedefs]
        out += [f"sidedef {{ {t} }}" for t in sidedefs]
        out += [f"sector {{ {t} }}" for t in sector_text]

        flags = " ".join(f"skill{i} = true;" for i in range(1, 6))
        flags += " single = true; coop = true; dm = true; class1 = true;"
        things = [(1, start[0], start[1], start_angle, start[2] if len(start) > 2 else 0, 0, ())]
        for number, x, y, angle, height, tid, args in things + self.things:
            extra = "".join(f" arg{i} = {v};" for i, v in enumerate(args))
            extra += f" id = {tid};" if tid else ""
            extra += f" height = {height}.0;" if height else ""
            out.append(
                f"thing {{ x = {x}.0; y = {y}.0; angle = {angle}; type = {number};{extra} {flags} }}"
            )
        return "\n".join(out) + "\n"

    def write(self, path, name, start, start_angle=0):
        text = self.textmap(start, start_angle).encode("ascii")
        path.write_bytes(wad([(name, b""), ("TEXTMAP", text), ("ENDMAP", b"")]))
        return path
