version "4.12"

// A soldier who always believes a barrier is in front of him: the case that
// used to send the cover code round in circles until the game crashed.
class CxProbeBarrierMan : CxTrooper
{
	override bool CxBarrierAhead() { return true; }
}

// Test probe, loaded only by tools/playprobe.py. Stands a target in front of
// the player, fires each weapon at it and logs what the target does.
class CxProbe : EventHandler
{
	Actor tgt;
	int hp0;
	Actor tgt2;
	String kind;
	CxGrenade last;
	int t;

	// Soldier room: make noise, then log every soldier once a second.
	void SoldierRoom()
	{
		let p = CxPathfinder(players[0].mo);
		// Stand the marine straight across a crate from the first rifleman,
		// so the soldiers must fire over their cover to hit him.
		if (t == 5)
		{
			p.SetOrigin((1000, 380, p.Pos.Z), false);
			p.Angle = 0;
		}
		if (t == 40)
		{
			Console.Printf("PROBE player fires");
			players[0].SetPSprite(PSP_WEAPON, players[0].ReadyWeapon.FindState("Fire"));
		}
		if (t % 35 == 0)
		{
			Console.Printf("PROBE t=%d player health=%d", t, p.health);
			let all = ThinkerIterator.Create("CxSoldier");
			CxSoldier s;
			int n = 0;
			while (s = CxSoldier(all.Next()))
			{
				n++;
				Console.Printf("PROBE   s%d hp=%d mode=%d crouch=%d pos=%d,%d mag=%d gren=%d sees=%d pin=%d broken=%d", n,
					s.health, s.mode, s.crouched, int(s.Pos.X), int(s.Pos.Y),
					s.magLeft, s.grenadesLeft, s.CxSees(p), s.pinnedTics, s.broken);
			}
		}
		// A frag at one soldier's feet, to see the men near it run.
		if (t == 350)
		{
			let all = ThinkerIterator.Create("CxSoldier");
			let s = CxSoldier(all.Next());
			if (s != null)
			{
				let g = Actor.Spawn("CxShotFrag", s.Pos + (40, 0, 0));
				g.target = p;
				Console.Printf("PROBE frag dropped at %d,%d", int(s.Pos.X), int(s.Pos.Y));
			}
		}
		// Kill most of the squad, to see the rest break.
		if (t == 440)
		{
			let points = ThinkerIterator.Create("CxCoverPoint");	// no real cover: only the barrier
			Actor point;
			while (point = Actor(points.Next()))
			{
				point.Destroy();
			}
			let me = players[0].mo;
			let man = CxSoldier(Actor.Spawn("CxProbeBarrierMan", me.Pos + (120, 0, 0)));
			man.target = me;
			man.alerted = true;
			man.SetStateLabel("See");
			Console.Printf("PROBE barrier man set in plain sight");
		}
		if (t == 500)
		{
			Console.Printf("PROBE barrier man survived");
		}
		if (t == 520)
		{
			// The marine dies in front of an alerted squad: the game must carry on.
			let dying = players[0].mo;
			dying.bInvulnerable = false;
			players[0].cheats &= ~(CF_GODMODE | CF_GODMODE2 | CF_BUDDHA);
			dying.DamageMobj(null, null, 100000, 'None', DMG_FORCED);
			Console.Printf("PROBE marine killed, health=%d", dying.health);
		}
		if (t == 600)
		{
			let all = ThinkerIterator.Create("CxSoldier");
			CxSoldier s;
			int kept = 0;
			while (s = CxSoldier(all.Next()))
			{
				if (s.health > 0 && ++kept > 2)
				{
					s.DamageMobj(p, p, 1000, 'Hitscan');
				}
			}
			Console.Printf("PROBE killed all but two");
		}
		if (t == 840)
		{
			Console.Printf("PROBE done");
		}
	}

	void KillSoldiers(int tid)
	{
		let p = players[0].mo;
		let all = ThinkerIterator.Create("CxSoldier");
		CxSoldier s;
		while (s = CxSoldier(all.Next()))
		{
			if (s.health > 0 && (tid == 0 || s.tid == tid))
			{
				s.DamageMobj(p, p, 5000, 'Hitscan');
			}
		}
	}

	int Living()
	{
		int n = 0;
		let all = ThinkerIterator.Create("CxSoldier");
		CxSoldier s;
		while (s = CxSoldier(all.Next()))
		{
			n += s.health > 0;
		}
		return n;
	}

	void GoToMark(int number)
	{
		let p = players[0].mo;
		let all = ThinkerIterator.Create("CxMark");
		CxMark m;
		while (m = CxMark(all.Next()))
		{
			if (m.args[0] == number)
			{
				p.SetOrigin(m.Pos, false);
				p.Vel = (0, 0, 0);
			}
		}
	}

	void Status(String what)
	{
		let p = CxPathfinder(players[0].mo);
		String mates = "";
		let all = ThinkerIterator.Create("CxMarine");
		CxMarine m;
		while (m = CxMarine(all.Next()))
		{
			mates = mates .. String.Format(" [joined=%d down=%d hp=%d far=%d]", m.joined, m.down, m.health, int(m.Distance2D(p)));
		}
		Console.Printf("PROBE t=%d %s | pos=%d,%d,%d hp=%d living=%d | objective='%s' banner='%s' | squad%s",
			t, what, int(p.Pos.X), int(p.Pos.Y), int(p.Pos.Z), p.health, Living(), p.objective, p.banner, mates);
	}

	// Map one: walk the mission from landing to extraction.
	// Each soldier type in turn shoots a marine who can be hurt; then he dies.
	void MapOneHurt()
	{
		static const String kinds[] = { "CxTrooper", "CxRaider", "CxBreacher", "CxMarksman", "CxGunner" };
		let p = CxPathfinder(players[0].mo);
		p.inBrief = false;
		int step = t / 120;
		if (t % 120 == 10 && step < 5)
		{
			p.A_SetHealth(100);
			p.bBuddha = true;
			let all = ThinkerIterator.Create(kinds[step]);
			CxSoldier s;
			while (s = CxSoldier(all.Next()))
			{
				if (s.health > 0 && s.GetClassName() == kinds[step])
				{
					s.SetOrigin(p.Pos + (170, 0, 0), false);
					s.target = p;
					s.alerted = true;
					s.SetStateLabel("See");
					Console.Printf("PROBE %s set on the marine", kinds[step]);
					break;
				}
			}
		}
		if (false)
		{
			let near = ThinkerIterator.Create("Actor");
			Actor n;
			String line = "";
			while (n = Actor(near.Next()))
			{
				if (n.Distance2D(p) < 900 && (n is "CxSoldier" || n is "CxMarine" || n.bMissile))
				{
					let so = CxSoldier(n);
					line = String.Format("%s %s(%d,%d,%d hp%d m%d)", line, n.GetClassName(), int(n.Pos.X - p.Pos.X), int(n.Pos.Y - p.Pos.Y), int(n.Pos.Z - p.Pos.Z), n.health, so ? so.mode : -1);
				}
			}
			Console.Printf("PROBE t=%d%s", t, line);
		}
		if (t % 30 == 0)
		{
			Console.Printf("PROBE t=%d marine health=%d armour=%d", t, p.health, p.CountInv("BasicArmor"));
		}
		if (t == 620)
		{
			p.bBuddha = false;
			p.A_SetHealth(1);
			Console.Printf("PROBE marine at 1 health");
		}
		if (t == 900)
		{
			Console.Printf("PROBE done");
		}
	}

	// Dies after the first checkpoint and presses fire: the game must put him back there.
	void MapTwoDeath()
	{
		let p = CxPathfinder(players[0].mo);
		p.inBrief = false;
		let died = CVar.FindCVar("cx_probe_died");
		if (died.GetInt() == 1 && p.health > 0)
		{
			Console.Printf("PROBE back at the checkpoint: t=%d health=%d objective='%s' living=%d", t, p.health, p.objective, Living());
			Console.Printf("PROBE done");
			died.SetInt(2);
			return;
		}
		if (t == 60) { KillSoldiers(11); }
		if (t == 150) { Status("checkpoint passed"); }
		if (t == 200 && p.health > 0)
		{
			KillSoldiers(0);
			p.DamageMobj(null, null, 100000, 'None', DMG_FORCED);
			died.SetInt(1);
			Console.Printf("PROBE marine killed at t=%d, living=%d", t, Living());
		}
		if (p.health <= 0)
		{
			// The probe cannot press keys; this is what DeathThink does when one is pressed.
			if (p.deadTics > 40) { p.player.playerstate = PST_ENTER; }
		}
		if (t == 600) { Console.Printf("PROBE never came back"); Console.Printf("PROBE done"); }
	}

	void MapThree()
	{
		let p = CxPathfinder(players[0].mo);
		p.inBrief = false;
		bool fuse = CVar.FindCVar("cx_probe_mode").GetInt() == 1;
		p.bInvulnerable = true;
		if (t == 10)
		{
			int stuck = 0, men = 0;
			let all = ThinkerIterator.Create("Actor");
			Actor a;
			while (a = Actor(all.Next()))
			{
				men += a is "CxSoldier";
				if (a.bIsMonster && !a.TestMobjLocation())
				{
					stuck++;
					Console.Printf("PROBE   STUCK %s at %d,%d", a.GetClassName(), int(a.Pos.X), int(a.Pos.Y));
				}
			}
			Console.Printf("PROBE map three: soldiers=%d stuck=%d sectors=%d", men, stuck, level.sectors.Size());
		}
		if (t == 60) { Status("start"); p.GiveInventory("CxHMAW", 1); p.GiveInventory("CxRocketRound", 3); }
		if (t == 80) { p.A_SelectWeapon("CxHMAW"); }
		if (t == 120) { Status("launcher taken"); p.SetOrigin((1700, 1280, 0), false); p.Angle = 0; }
		if (t == 130) { p.player.SetPSprite(PSP_WEAPON, p.player.ReadyWeapon.FindState("Fire")); }
		if (t == 136) { Console.Printf("PROBE weapon=%s rockets flying=%d", p.player.ReadyWeapon ? p.player.ReadyWeapon.GetClassName() : 'none', ThinkerIterator.Create("CxRocket").Next() != null); }
		if (t == 200)
		{
			Status("stairwell sprung");
			let all = ThinkerIterator.Create("CxSoldier");
			CxSoldier s;
			while (s = CxSoldier(all.Next()))
			{
				if (s.health > 0 && !(s is "CxHeavy"))
				{
					s.DamageMobj(p, p, 5000, 'Hitscan');
				}
			}
			GoToMark(6);
		}
		if (t == 240)
		{
			Status("at the dish");
			int reach = 0;
			let all = ThinkerIterator.Create("CxChargePoint");
			CxChargePoint c;
			while (c = CxChargePoint(all.Next()))
			{
				p.SetOrigin(c.Pos + (c.Pos.X < 3200 ? -40 : 0, c.Pos.Y < 1200 ? -40 : (c.Pos.Y > 1400 ? 40 : 0), 0), false);
				p.Angle = p.AngleTo(c);
				reach += p.CxUsable() == c;
				c.Used(p);
			}
			Console.Printf("PROBE charges the use key could reach: %d of 3, standing at floor %d", reach, int(p.floorz));
		}
		if (t == 280) { Status("charges set"); Console.Printf("PROBE fuse=%d heavy health=%d", p.timerTics, CxHeavy(ThinkerIterator.Create("CxHeavy").Next()).health); }
		if (fuse)
		{
			if (t == 290) { p.timerTics = 40; }
			if (t == 380) { Console.Printf("PROBE after the fuse ran out: health=%d", p.health); Console.Printf("PROBE done"); }
			return;
		}
		if (t == 300)
		{
			let h = CxHeavy(ThinkerIterator.Create("CxHeavy").Next());
			int before = h.health;
			h.DamageMobj(p, p, 100, 'Hitscan');
			int bullet = before - h.health;
			before = h.health;
			h.DamageMobj(p, p, 100, 'Blast');
			Console.Printf("PROBE heavy takes %d of a 100 bullet hit and %d of a 100 blast", bullet, before - h.health);
			KillSoldiers(0);
		}
		if (t == 360) { Status("heavy dead"); GoToMark(5); }
		if (t == 380) { Console.Printf("PROBE on the pad at floor %d, fuse=%d", int(p.floorz), p.timerTics); }
		if (t == 420) { Status("at the pad"); Console.Printf("PROBE banner='%s'", p.banner); Console.Printf("PROBE done"); }
	}

	void MapTwo()
	{
		let p = CxPathfinder(players[0].mo);
		p.inBrief = false;
		if (CVar.FindCVar("cx_probe_mode").GetInt() == 1)
		{
			MapTwoDeath();
			return;
		}
		p.bInvulnerable = true;
		if (t == 10)
		{
			int stuck = 0, men = 0;
			let all = ThinkerIterator.Create("Actor");
			Actor a;
			while (a = Actor(all.Next()))
			{
				men += a is "CxSoldier";
				if (a.bIsMonster && !a.TestMobjLocation())
				{
					stuck++;
					Console.Printf("PROBE   STUCK %s at %d,%d", a.GetClassName(), int(a.Pos.X), int(a.Pos.Y));
				}
			}
			Console.Printf("PROBE map two: soldiers=%d stuck=%d sectors=%d", men, stuck, level.sectors.Size());
		}
		if (t == 40) { Console.Printf("PROBE banner at map two start: '%s'", p.banner); }
		if (t == 60) { Status("start"); KillSoldiers(11); }
		if (t == 200) { Status("yard clear"); p.SetOrigin((1200, 1280, 0), false); }
		if (t == 230) { Console.Printf("PROBE in the hall at %d,%d floor %d", int(p.Pos.X), int(p.Pos.Y), int(p.floorz)); KillSoldiers(0); }
		if (t == 250)
		{
			let all = ThinkerIterator.Create("CxConsole");
			let c = CxConsole(all.Next());
			p.SetOrigin(c.Pos + (-56, 0, 0), false);
			c.Used(p);
		}
		if (t == 300) { Status("console used"); p.SetOrigin((3700, 1280, 0), false); }
		if (t == 420) { Status("past the blast door"); p.SetOrigin((3900, 1280, 0), false); }
		if (t == 460) { Status("ambush sprung"); KillSoldiers(0); GoToMark(5); }
		if (t == 500) { Status("at the lift"); Console.Printf("PROBE done"); }
	}

	void MapOne()
	{
		if (CVar.FindCVar("cx_probe_mode").GetInt() == 1)
		{
			MapOneHurt();
			return;
		}
		let p = CxPathfinder(players[0].mo);
		p.inBrief = false;		// nobody is there to press fire
		if (t == 5)
		{
			int soldiers = 0, stuck = 0, outside = 0, upstairs = 0, trees = 0;
			let all = ThinkerIterator.Create("Actor");
			Actor a;
			while (a = Actor(all.Next()))
			{
				if (a is "CxTree") { trees++; }
				if (a is "CxSoldier")
				{
					soldiers++;
					upstairs += a.Pos.Z > 100;
				}
				if (a.bIsMonster && !a.TestMobjLocation())
				{
					stuck++;
					Console.Printf("PROBE   STUCK %s at %d,%d,%d", a.GetClassName(), int(a.Pos.X), int(a.Pos.Y), int(a.Pos.Z));
				}
				if ((a.bIsMonster || a is "Inventory" || a is "CxMark") && !level.IsPointInLevel(a.Pos))
				{
					outside++;
					Console.Printf("PROBE   OUTSIDE %s at %d,%d", a.GetClassName(), int(a.Pos.X), int(a.Pos.Y));
				}
			}
			int inLine = 0, inSight = 0;
			let men = ThinkerIterator.Create("CxSoldier");
			CxSoldier man;
			while (man = CxSoldier(men.Next()))
			{
				if (man.Distance2D(p) < 1000 && man.CheckSight(p))
				{
					inLine++;
					inSight += man.CxSees(p);
				}
			}
			Console.Printf("PROBE sight at the landing: clear line %d, of those can pick him out %d, floor here %d", inLine, inSight, int(p.floorz));
			Console.Printf("PROBE map one: soldiers=%d above ground=%d trees=%d stuck=%d outside=%d sectors=%d",
				soldiers, upstairs, trees, stuck, outside, level.sectors.Size());
		}
		if (t == 30) { Status("landing"); }
		if (t == 60) { GoToMark(1); }
		if (t == 90) { Status("at link-up"); }
		if (t == 100) { KillSoldiers(11); }
		if (t == 115) { KillSoldiers(12); }
		if (t == 130) { KillSoldiers(13); }
		if (t == 160) { Status("picquets dead"); }
		if (t == 170) { GoToMark(3); }
		if (t == 215) { Status("at gate"); }
		// A real fight in the yard, the marine made tough enough to watch it.
		if (t == 220)
		{
			p.SetOrigin((5620, 2752, 0), false);
			p.Angle = 0;
			p.health = 2000;
			p.player.health = 2000;
			p.A_AlertMonsters();
		}
		if (t > 220 && t < 640 && t % 105 == 0) { Status("yard fight"); }
		if (t == 330 || t == 500)
		{
			let all = ThinkerIterator.Create("CxSoldier");
			CxSoldier s;
			while (s = CxSoldier(all.Next()))
			{
				if (s.health > 0 && s.Pos.X < 6784)
				{
					Console.Printf("PROBE   yard hp=%d alerted=%d mode=%d crouch=%d pos=%d,%d mag=%d sees=%d target=%s broken=%d unseen=%d",
						s.health, s.alerted, s.mode, s.crouched, int(s.Pos.X), int(s.Pos.Y), s.magLeft, s.CxSees(p),
						s.target ? s.target.GetClassName() : 'none', s.broken, s.unseenTics);
				}
			}
		}
		if (t == 640)
		{
			KillSoldiers(0);
			let all = ThinkerIterator.Create("CxConsole");
			let c = CxConsole(all.Next());
			p.SetOrigin(c.Pos + (-48, 0, 0), false);
		}
		if (t == 660)
		{
			Status("upper floor, before console");
			let all = ThinkerIterator.Create("CxConsole");
			let c = CxConsole(all.Next());
			p.Angle = p.AngleTo(c);
			Console.Printf("PROBE use key on the console: %d", p.CxTryUse());
		}
		if (t == 700) { Status("console used"); }
		if (t == 960) { Status("wave 1 expected"); KillSoldiers(0); }
		if (t == 1090) { Status("wave 2 expected"); KillSoldiers(0); }
		if (t == 1220) { Status("wave 3 expected"); KillSoldiers(0); }
		if (t == 1270) { Status("waves over"); GoToMark(9); }
		if (t == 1300) { Status("on the roof"); }
		if (t == 1305) { Console.Printf("PROBE done"); }
		if (t == 1620) { Console.Printf("PROBE level did NOT end"); Console.Printf("PROBE done"); }
		if (t == 520 && false) { Console.Printf("PROBE done"); }
	}

	// As if carried over from map one: the mission must clear last map's card.
	override void WorldLoaded(WorldEvent e)
	{
		let p = CxPathfinder(players[0].mo);
		if (p != null && Level.MapName ~== "E1M2")
		{
			p.banner = "MISSION COMPLETE";
		}
	}

	// The MGL, Type 2 AMR and PPC: take each, fire it both ways, reload it.
	void NewGuns(PlayerPawn p)
	{
		static const String guns[] = { "CxMGL", "CxAMR", "CxPPC" };
		static const String spare[] = { "CxRound28", "CxMagAMR", "CxCellPPC" };
		static const String shot[] = { "CxRound28Shot", "CxTarget", "CxPPCBolt" };
		for (int i = 0; i < 3; i++)
		{
			int t0 = 40 + i * 160;
			if (t == t0) { if (tgt) { tgt.Destroy(); } tgt = Actor.Spawn("CxTarget", p.Pos + (Actor.AngleToVector(p.Angle, 300), 0)); p.GiveInventory(guns[i], 1); p.GiveInventory(spare[i], 3); p.A_SelectWeapon(guns[i]); }
			let w = CxWeapon(p.player.ReadyWeapon);
			if (w == null) { continue; }
			if (t == t0 + 30) { hp0 = tgt ? tgt.health : 0; Console.Printf("PROBE %s ready=%s loaded=%d", guns[i], w.GetClassName(), w.loaded); p.player.SetPSprite(PSP_WEAPON, w.FindState("Fire")); }
			if (t == t0 + 36) { Console.Printf("PROBE %s fire: loaded=%d flying=%d target lost %d", guns[i], w.loaded, ThinkerIterator.Create(shot[i]).Next() != null, hp0 - (tgt ? tgt.health : 0)); }
			if (t == t0 + 70) { p.player.SetPSprite(PSP_WEAPON, w.FindState("AltFire")); }
			if (t == t0 + 92) { Console.Printf("PROBE %s alt: loaded=%d zoom=%.1f", guns[i], w.loaded, p.player.FOV); }
			if (t == t0 + 100) { p.player.SetPSprite(PSP_WEAPON, w.FindState("Reload")); }
			if (t == t0 + 158) { Console.Printf("PROBE %s reload: loaded=%d spare=%d", guns[i], w.loaded, p.CountInv(spare[i])); }
		}
		if (t == 540) { Console.Printf("PROBE done"); }
	}

	override void WorldTick()
	{
		t++;
		if (Level.MapName ~== "E1M2")
		{
			if (players[0].mo != null)
			{
				MapTwo();
			}
			return;
		}
		if (Level.MapName ~== "E1M3")
		{
			if (players[0].mo != null)
			{
				MapThree();
			}
			return;
		}
		if (Level.MapName ~== "E1M1")
		{
			if (players[0].mo != null)
			{
				MapOne();
			}
			return;
		}
		if (Level.MapName ~== "TEST02")
		{
			if (players[0].mo != null)
			{
				SoldierRoom();
			}
			return;
		}
		let p = players[0].mo;
		if (p == null)
		{
			return;
		}
		if (CVar.FindCVar("cx_probe_mode").GetInt() == 2)
		{
			NewGuns(p);
			return;
		}
		if (CVar.FindCVar("cx_probe_mode").GetInt() == 3)
		{
			Blast(p);
			return;
		}
		if (t == 20)
		{
			tgt = Actor.Spawn("CxTarget", p.Pos + (Actor.AngleToVector(p.Angle, 160), 0));
			Console.Printf("PROBE spawned target");
		}
		if (t == 30 || t == 70)
		{
			let w = players[0].ReadyWeapon;
			Console.Printf("PROBE firing %s", w ? w.GetClassName() .. "" : "none");
			if (w != null)
			{
				players[0].SetPSprite(PSP_WEAPON, w.FindState("Fire"));
			}
		}
		if (t == 60)
		{
			Console.Printf("PROBE slope=%f autoaim=%f", p.BulletSlope(), players[0].GetAutoaim());
		}
		if (t == 100)
		{
			Console.Printf("PROBE wrist");
			CxPathfinder(p).CxFireWrist();
		}
		if (t >= 29 && t <= 115 && tgt != null)
		{
			let cw = CxWeapon(players[0].ReadyWeapon);
			Console.Printf("PROBE t=%d health=%d frame=%d loaded=%d dist=%d pitch=%d", t, tgt.health, tgt.frame,
				cw ? cw.loaded : -1, int(p.Distance2D(tgt)), int(p.Pitch));
		}
		// Grenades: a fresh target far from the player, one grenade at its feet.
		if (t == 102 || t == 108)
		{
			Vector3 spot = p.Pos + (Actor.AngleToVector(p.Angle + (t == 102 ? 40 : -40), 420), 0);
			tgt2 = Actor.Spawn("CxTarget", spot);
			let g = CxGrenade(Actor.Spawn(t == 102 ? "CxShotFrag" : "CxShotPlasma", spot + (40, 0, 0)));
			g.target = p;
			last = g;
			kind = t == 102 ? "frag" : "plasma";
		}
		// The fuse is set a tic later: the grenade sets its own on its first tic.
		if ((t == 103 || t == 109) && last != null)
		{
			last.fuse = 1;
		}
		if ((t == 107 || t == 115) && tgt2 != null)
		{
			Console.Printf("PROBE %s target health=%d", kind, tgt2.health);
		}
		// One rifleman 300 units in front of the marine: does he hit?
		if (t == 116)
		{
			let m = Actor.Spawn("CxTrooper", p.Pos + (Actor.AngleToVector(p.Angle, 300), 0));
			m.target = p;
			m.SetStateLabel("See");
			Console.Printf("PROBE rifleman spawned, player health=%d", p.health);
		}
		if (t == 220 || t == 320)
		{
			Console.Printf("PROBE after %d tics facing a rifleman, player health=%d", t - 116, p.health);
		}
		if (t == 321)
		{
			Console.Printf("PROBE done");
		}
	}

	// A rocket and a 28 mm round fired at a soldier 300 units ahead, and a lean check.
	Actor victim;
	void Blast(Actor p)
	{
		if (t == 20 || t == 90)
		{
			victim = Actor.Spawn("CxTrooper", p.Pos + (Actor.AngleToVector(p.Angle, 300), 0));
			p.A_SetPitch(0);
			let m = p.SpawnPlayerMissile(t == 20 ? "CxRocket" : "CxRound28Flat", noautoaim: true);
			Console.Printf("PROBE fired %s at z=%d eye=%d, victim hp=%d", m.GetClassName(), int(m.Pos.Z - p.Pos.Z), int(p.player.viewz - p.Pos.Z), victim.health);
		}
		if (t == 60 || t == 130)
		{
			Console.Printf("PROBE after blast victim hp=%d", victim ? victim.health : -999);
			if (victim) { victim.Destroy(); }
		}
		if (t == 140 || t == 180)
		{
			p.A_SetPitch(t == 140 ? 0 : 10); p.SetOrigin((p.Pos.X, p.Pos.Y, p.Pos.Z), false); p.A_SetAngle(t == 140 ? 0 : 180);
			p.GiveInventory("CxHMAW", 1); p.GiveInventory("CxMGL", 1);
			let w = Weapon(p.FindInventory(t == 140 ? "CxHMAW" : "CxMGL"));
			players[0].ReadyWeapon = w; players[0].PendingWeapon = WP_NOCHANGE;
			players[0].SetPSprite(PSP_WEAPON, w.FindState("Fire"));
		}
		if ((t > 140 && t < 152) || (t > 180 && t < 192))
		{
			let it = ThinkerIterator.Create("CxRocket");
			Actor m;
			while (m = Actor(it.Next()))
			{
				Console.Printf("PROBE in flight %s vel=%.1f,%.1f,%.1f rise=%.1f deg, player pitch=%.1f", m.GetClassName(), m.Vel.X, m.Vel.Y, m.Vel.Z, atan2(m.Vel.Z, m.Vel.XY.Length()), p.Pitch);
			}
		}
		if (t == 200) { Console.Printf("PROBE done"); }
	}
}
