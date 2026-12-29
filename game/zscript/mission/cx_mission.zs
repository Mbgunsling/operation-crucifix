// The mission layer: objectives, radio messages, checkpoints and counter-
// attacks. A map names its mission class in game/mapinfo.txt; the class reads
// marks placed in the map and moves through numbered stages.

// An invisible numbered point in a map. The number is the thing's first argument.
class CxMark : Actor
{
	Default
	{
		Radius 8;
		Height 8;
		+NOBLOCKMAP
		+NOGRAVITY
		+NOINTERACTION
	}

	States
	{
	Spawn:
		TNT1 A -1;
		Stop;
	}
}

// Something the marine uses once: a console, a radio set.
class CxConsole : Actor
{
	bool wasUsed;

	Default
	{
		Radius 20;
		Height 48;
		+SOLID
	}

	override bool Used(Actor user)
	{
		if (!wasUsed)
		{
			wasUsed = true;
			A_StartSound("cx/pickup");
			SetStateLabel("Done");
		}
		return true;
	}

	States
	{
	Spawn:
		CXCN A -1 Bright;
		Stop;
	Done:
		CXCN B -1;
		Stop;
	}
}

class CxMission : EventHandler
{
	const RADIO_TICS = 160;
	const WAVE_TID = 99;
	// Ambush n: a mark numbered MARK_AMBUSH + n on the trail, soldiers with thing
	// id AMBUSH_TID + n hidden behind a thicket with sector tag AMBUSH_TAG + n.
	const MARK_AMBUSH = 60;
	const AMBUSH_TID = 40;
	const AMBUSH_TAG = 910;
	const AMBUSHES = 16;
	bool sprung[16];

	int step;
	int stageTics;
	Array<String> radioQueue;

	CxPathfinder Marine()
	{
		return CxPathfinder(players[0].mo);
	}

	bool briefShown, briefHeld;
	int briefTime;

	// Maps with a briefing screen say so here.
	virtual bool HasBrief()
	{
		return false;
	}

	virtual String BriefPic()
	{
		return "CXBRF1";
	}

	void Advance(int next)
	{
		step = next;
		stageTics = 0;
	}

	int savedAt;

	// A checkpoint: the game is saved, and dying returns the marine here.
	void Save()
	{
		if (Marine().health > 0 && level.maptime > savedAt + 35)
		{
			savedAt = level.maptime;
			level.MakeAutoSave();
		}
	}

	void Objective(String words)
	{
		Save();
		let p = Marine();
		p.objective = words;
		p.A_StartSound("cx/pickup", CHAN_AUTO);
	}

	// One short line; the display shows it beside the radio mark.
	void Radio(String words)
	{
		radioQueue.Push(words);
	}

	CxMark Mark(int number)
	{
		let all = ThinkerIterator.Create("CxMark");
		CxMark m;
		while (m = CxMark(all.Next()))
		{
			if (m.args[0] == number)
			{
				return m;
			}
		}
		return null;
	}

	bool Near(int number, double reach, double tall = 64)
	{
		let m = Mark(number);
		let p = Marine();
		return m != null && p.Distance2D(m) < reach && abs(p.Pos.Z - m.Pos.Z) < tall;
	}

	// Living soldiers with this thing id; 0 counts every living soldier.
	int Alive(int tid)
	{
		int n = 0;
		let all = ThinkerIterator.Create("CxSoldier");
		CxSoldier s;
		while (s = CxSoldier(all.Next()))
		{
			if (s.health > 0 && (tid == 0 || s.tid == tid))
			{
				n++;
			}
		}
		return n;
	}

	bool ConsoleUsed()
	{
		let all = ThinkerIterator.Create("CxConsole");
		CxConsole c;
		while (c = CxConsole(all.Next()))
		{
			if (c.wasUsed)
			{
				return true;
			}
		}
		return false;
	}

	// One soldier at a mark, already hunting the marine.
	void Reinforce(int number, class<CxSoldier> type)
	{
		let m = Mark(number);
		if (m == null)
		{
			return;
		}
		let s = CxSoldier(Actor.Spawn(type, m.Pos));
		if (s != null)
		{
			s.ChangeTid(WAVE_TID);
			s.target = Marine();
			s.SetStateLabel("See");
		}
	}

	void SquadJoin()
	{
		let all = ThinkerIterator.Create("CxMarine");
		CxMarine m;
		while (m = CxMarine(all.Next()))
		{
			m.CxJoin();
		}
	}

	// Squadmates get up and catch up.
	void Checkpoint()
	{
		Save();
		let all = ThinkerIterator.Create("CxMarine");
		CxMarine m;
		while (m = CxMarine(all.Next()))
		{
			m.CxRevive(Marine());
		}
	}

	override void WorldTick()
	{
		let p = Marine();
		if (p == null)
		{
			return;
		}
		if (!briefShown)
		{
			briefShown = true;
			p.inBrief = HasBrief();
			p.banner = "";			// the marine travels between maps: last map's card must not come with him
			p.objective = "";
			p.radioLine = "";
			p.radioTics = 0;
			p.timerTics = 0;
			p.briefPic = BriefPic();
		}
		if (p.inBrief)
		{
			p.Vel = (0, 0, 0);
			p.player.cheats |= CF_FROZEN;
			briefHeld = true;
			briefTime++;
			if (briefTime > 525 || (p.player.cmd.buttons & (BT_ATTACK | BT_USE | BT_JUMP)))		// closes itself after 15 seconds
			{
				p.inBrief = false;
				p.briefTics = 20;
			}
			return;
		}
		if (briefHeld)
		{
			briefHeld = false;
			p.player.cheats &= ~CF_FROZEN;
		}
		if (p.radioTics > 0)
		{
			p.radioTics--;
		}
		else if (radioQueue.Size() > 0)
		{
			p.radioLine = radioQueue[0];
			p.radioTics = RADIO_TICS;
			radioQueue.Delete(0);
			p.A_StartSound("cx/radio", CHAN_AUTO);
		}
		for (int n = 0; n < AMBUSHES; n++)
		{
			if (!sprung[n] && Near(MARK_AMBUSH + n, 230, 400))
			{
				sprung[n] = true;
				level.ExecuteSpecial(Floor_LowerToLowest, p, null, false, AMBUSH_TAG + n, 255);
				let all = ThinkerIterator.Create("CxSoldier");
				CxSoldier s;
				while (s = CxSoldier(all.Next()))
				{
					if (s.health > 0 && s.tid == AMBUSH_TID + n)
					{
						s.target = p;
						s.SetStateLabel("See");
					}
				}
			}
		}
		stageTics++;
		Stage();
	}

	virtual void Stage() {}
}

// Map one: the Pathfinder's landing.
class CxMissionE1M1 : CxMission
{
	const CAMP = 11;
	const GULLY = 12;
	const ROADBLOCK = 13;
	const GATE_TAG = 901;
	const MARK_LINKUP = 1;
	const MARK_GATE = 3;
	const MARK_ROOF = 9;
	const MARK_WAVE = 50;
	const WAVE_MARKS = 6;
	const WAVES = 3;
	const WAVE_SIZE = 5;
	const WAVE_GAP = 420;

	int wave;
	int waveWait;

	override bool HasBrief()
	{
		return true;
	}

	// A won fight: the barrier ahead sinks, the squad gets up.
	void Barrier(int number)
	{
		level.ExecuteSpecial(Floor_LowerToLowest, Marine(), null, false, GATE_TAG + number, 64);
		Marine().A_StartSound("cx/radio", CHAN_AUTO);
		Checkpoint();
	}

	override void Stage()
	{
		let p = Marine();
		switch (step)
		{
		case 0:
			if (stageTics == 35)
			{
				Radio("TEAM IS NORTH");
				Objective("LINK UP");
			}
			if (Near(MARK_LINKUP, 220))
			{
				SquadJoin();
				Radio("CAMP IS EAST");
				Objective("CLEAR THE CAMP");
				Advance(10);
			}
			break;
		case 10:
			if (stageTics > 35 && Alive(CAMP) == 0)
			{
				Barrier(0);
				Radio("GULLY IS SOUTH");
				Objective("CROSS THE GULLY");
				Advance(11);
			}
			break;
		case 11:
			if (stageTics > 35 && Alive(GULLY) == 0)
			{
				Barrier(1);
				Radio("CHECKPOINT IS NORTH");
				Objective("TAKE THE CHECKPOINT");
				Advance(12);
			}
			break;
		case 12:
			if (stageTics > 35 && Alive(ROADBLOCK) == 0)
			{
				Barrier(2);
				Radio("GATE IS OPEN");
				Objective("THROUGH THE GATE");
				Advance(2);
			}
			break;
		case 2:
			if (Near(MARK_GATE, 160))
			{
				Radio("UPPER FLOOR");
				Objective("SIGNALS ROOM");
				Advance(3);
			}
			break;
		case 3:
			if (ConsoleUsed())
			{
				Checkpoint();
				Radio("AN-MG ON THE ROOF");
				Objective("HOLD THE BLOCK");
				wave = 0;
				waveWait = 280;
				Advance(4);
			}
			break;
		case 4:
			waveWait--;
			if (wave < WAVES && (waveWait <= 0 || (wave > 0 && Alive(WAVE_TID) == 0 && waveWait > 105)))
			{
				if (waveWait > 0)
				{
					waveWait = 105;
					break;
				}
				for (int i = 0; i < WAVE_SIZE; i++)
				{
					Reinforce(MARK_WAVE + (wave * 2 + i) % WAVE_MARKS, "CxTrooper");
				}
				wave++;
				waveWait = WAVE_GAP;
				p.A_StartSound("cx/radio", CHAN_AUTO);
			}
			if (wave == WAVES && Alive(WAVE_TID) == 0)
			{
				Checkpoint();
				Radio("RAZOR ON STATION");
				Objective("GET TO THE ROOF");
				Advance(5);
			}
			break;
		case 5:
			if (Near(MARK_ROOF, 200))
			{
				p.objective = "";
				p.banner = "MISSION COMPLETE";
				Advance(6);
			}
			break;
		case 6:
			if (stageTics == 245)
			{
				level.ExitLevel(0, false);
			}
			break;
		}
	}
}

// Episode 1, map 2: The Relay. PROPOSAL by Claude (docs/CAMPAIGN.md).
class CxMissionE1M2 : CxMission
{
	const YARD = 11;
	const DOOR_IN = 901;
	const DOOR_BLAST = 902;
	const MARK_LIFT = 5;

	override bool HasBrief()
	{
		return true;
	}

	override String BriefPic()
	{
		return "CXBRF2";
	}

	void Open(int tag)
	{
		level.ExecuteSpecial(Floor_LowerToLowest, Marine(), null, false, tag, 32);
		Marine().A_StartSound("cx/radio", CHAN_AUTO);
		Checkpoint();
	}

	override void Stage()
	{
		let p = Marine();
		switch (step)
		{
		case 0:
			if (stageTics == 20)
			{
				SquadJoin();
			}
			if (stageTics == 35)
			{
				Radio("RELAY AHEAD");
				Objective("CLEAR THE YARD");
			}
			if (stageTics > 35 && Alive(YARD) == 0)
			{
				Open(DOOR_IN);
				Radio("DOOR IS OPEN");
				Objective("FIND THE CONTROL ROOM");
				Advance(10);
			}
			break;
		case 10:
			if (ConsoleUsed())
			{
				Open(DOOR_BLAST);
				Radio("BLAST DOOR OPEN");
				Objective("REACH THE LIFT");
				Advance(20);
			}
			break;
		case 20:
			if (Near(MARK_LIFT, 72))
			{
				p.objective = "";
				p.banner = "MISSION COMPLETE";
				Advance(21);
			}
			break;
		case 21:
			if (stageTics == 175)
			{
				level.ExitLevel(0, false);
			}
			break;
		}
	}
}

// Map three: the dish. Launcher, the stairwells, three charges, the heavy, the pad.
class CxMissionE1M3 : CxMission
{
	const ROOF = 11;
	const BOSS = 30;
	const DOOR_BUNKER = 903;
	const GATE_PAD = 904;
	const MARK_PAD = 5;
	const MARK_DISH = 6;
	const MARK_BOWL = 7;
	const MARK_WAVE = 20;
	const FUSE_TICS = 6300;			// three minutes
	const GRACE_TICS = 1575;		// the least time left for the run to the pad

	int shown;
	int waveTics[2];

	override bool HasBrief()
	{
		return true;
	}

	override String BriefPic()
	{
		return "CXBRF3";
	}

	void Open(int tag)
	{
		level.ExecuteSpecial(Floor_LowerToLowest, Marine(), null, false, tag, 32);
		Marine().A_StartSound("cx/radio", CHAN_AUTO);
		Checkpoint();
	}

	int Charges()
	{
		int n = 0;
		let all = ThinkerIterator.Create("CxChargePoint");
		CxChargePoint c;
		while (c = CxChargePoint(all.Next()))
		{
			n += c.wasUsed;
		}
		return n;
	}

	// Three more men up a stairwell, if there is room for them.
	void Wave(int first)
	{
		for (int i = 0; i < 3; i++)
		{
			let m = Mark(first + i);
			if (m == null)
			{
				continue;
			}
			class<CxSoldier> type = "CxTrooper";
			if (i == 1)
			{
				type = "CxRaider";
			}
			else if (i == 2)
			{
				type = "CxBreacher";
			}
			let s = CxSoldier(Actor.Spawn(type, m.Pos));
			if (s == null)
			{
				continue;
			}
			if (!s.TestMobjLocation())
			{
				s.Destroy();
				continue;
			}
			s.ChangeTid(WAVE_TID);
			s.target = Marine();
			s.SetStateLabel("See");
		}
	}

	void Blast()
	{
		let m = Mark(MARK_BOWL);
		if (m != null)
		{
			Actor.Spawn("CxDishBlast", m.Pos + (frandom(-320, 320), frandom(-320, 320), frandom(60, 340)));
		}
	}

	override void Stage()
	{
		let p = Marine();
		if (step >= 30 && step <= 40 && p.timerTics > 0 && p.health > 0)
		{
			p.timerTics--;
			if (p.timerTics == 0)
			{
				for (int i = 0; i < 6; i++)
				{
					Blast();
				}
				p.objective = "";
				p.DamageMobj(null, null, 100000, 'Blast', DMG_FORCED);
				return;
			}
		}
		switch (step)
		{
		case 0:
			if (stageTics == 20)
			{
				SquadJoin();
			}
			if (stageTics == 35)
			{
				Radio("ON THE ROOF");
				Objective("TAKE THE LAUNCHER");
			}
			if (stageTics > 35 && p.CountInv("CxHMAW") > 0)
			{
				Checkpoint();
				Radio("THEY KNOW");
				Objective("FIGHT THROUGH TO THE DISH");
				Advance(10);
			}
			break;
		case 10:
			for (int n = 0; n < 2; n++)
			{
				if (sprung[n])
				{
					waveTics[n]++;
					if (waveTics[n] == 350 || waveTics[n] == 770)
					{
						Wave(MARK_WAVE + 3 * n);
					}
				}
			}
			if (Near(MARK_DISH, 360))
			{
				Checkpoint();
				Radio("DISH AHEAD");
				Objective("SET THREE CHARGES");
				Advance(20);
			}
			break;
		case 20:
			{
				int n = Charges();
				if (n != shown && n < 3)
				{
					shown = n;
					Radio(String.Format("CHARGE %d OF 3", n));
				}
				if (n >= 3)
				{
					p.timerTics = FUSE_TICS;
					Open(DOOR_BUNKER);
					Radio("HEAVY ON THE ROOF");
					Objective("KILL THE HEAVY");
					Advance(30);
				}
			}
			break;
		case 30:
			if (stageTics > 20 && Alive(BOSS) == 0)
			{
				p.timerTics = max(p.timerTics, GRACE_TICS);
				Open(GATE_PAD);
				Radio("RAZOR INBOUND");
				Objective("GET TO THE PAD");
				Advance(40);
			}
			break;
		case 40:
			if (Near(MARK_PAD, 160))
			{
				p.timerTics = 0;
				p.objective = "";
				p.banner = "MISSION COMPLETE";
				Advance(41);
			}
			break;
		case 41:
			if (stageTics % 9 == 0)
			{
				Blast();
			}
			if (stageTics == 210)
			{
				level.ExitLevel(0, false);
			}
			break;
		}
	}
}
