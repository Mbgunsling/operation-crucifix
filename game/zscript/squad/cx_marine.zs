// A Pathfinder squadmate. He waits where he is placed until the mission
// script has him join, then follows the marine and fires on soldiers who are
// already in the fight, so the player still chooses when it starts.
//
// He cannot be lost: when badly hit he goes down, and gets up again at the
// next checkpoint. He never blocks the player, and the player's fire and his
// own never hurt each other.
class CxMarine : Actor
{
	const THINK_TICS = 3;
	const FOLLOW_RANGE = 200.0;
	const TOO_CLOSE = 72.0;
	const CATCH_UP_GAP = 88.0;
	const SIGHT_RANGE = 1500.0;
	const LEFT_BEHIND = 750.0;
	const LEFT_BEHIND_HEIGHT = 100.0;
	const LEFT_BEHIND_TICS = 105;
	const SHOT_POWER = 9;
	const SHOT_SPREAD = 4.0;
	const BURST = 3;
	const MUZZLE_RAISE = 14.0;

	bool joined;
	bool down;
	Actor foe;
	CxSeekSpot seek;
	int fireWait;
	int burstLeft;
	int lookWait;
	int behindTics;

	Default
	{
		Monster;
		+FRIENDLY
		-COUNTKILL
		+FLOORCLIP
		Health 150;
		Radius 16;
		Height 56;
		Scale 0.5;
		Speed 12;
		Mass 100;
		PainChance 0;
		BloodType "CxBlood";
		Tag "Pathfinder";
	}

	Vector2 stepFrom;
	int stepTics;

	// walk frames (F G H I) while moving
	override void Tick()
	{
		Super.Tick();
		// Which Marines these are follows the episode: Pathfinders, standard Marines, Hellhawks.
		String episode = level.MapName.Left(2);
		if (episode ~== "E2")
		{
			sprite = GetSpriteIndex("CXMA");
		}
		else if (episode ~== "E3")
		{
			sprite = GetSpriteIndex("CXHH");
		}
		else
		{
			sprite = GetSpriteIndex("CXPA");
		}
		if (health > 0 && InStateSequence(CurState, SeeState))
		{
			if (Pos.XY != stepFrom)
			{
				stepFrom = Pos.XY;
				stepTics = 8;
			}
			if (stepTics > 0)
			{
				stepTics--;
				frame = 5 + (level.maptime / 5) % 4;
			}
		}
	}

	override void PostBeginPlay()
	{
		Super.PostBeginPlay();
		movedir = 8;
		seek = CxSeekSpot(Spawn("CxSeekSpot", Pos));
	}

	override bool CanCollideWith(Actor other, bool passive)
	{
		return other.player == null && !(other is "CxMarine");
	}

	override int DamageMobj(Actor inflictor, Actor source, int damage, Name mod, int flags, double angle)
	{
		if (down || (source != null && (source.player != null || source is "CxMarine")))
		{
			return 0;
		}
		if (damage >= health)
		{
			CxGoDown();
			return 0;
		}
		return Super.DamageMobj(inflictor, source, damage, mod, flags, angle);
	}

	void CxSay(String words)
	{
	}

	void CxJoin()
	{
		if (!joined)
		{
			joined = true;
			SetStateLabel("See");
		}
	}

	void CxGoDown()
	{
		down = true;
		foe = null;
		health = 1;
		bShootable = false;
		bSolid = false;
		CxSay("I'm hit! Going down!");
		SetStateLabel("Down");
	}

	// Called by the mission script at a checkpoint.
	void CxRevive(Actor lead)
	{
		health = SpawnHealth();
		if (down)
		{
			down = false;
			bShootable = true;
			bSolid = true;
			CxSay("Back on my feet.");
		}
		if (joined)
		{
			if (Distance2D(lead) > LEFT_BEHIND)
			{
				CxCatchUp(lead);
			}
			SetStateLabel("See");
		}
	}

	// Move to a clear spot behind or beside the marine, never on top of him.
	void CxCatchUp(Actor lead)
	{
		Vector3 was = Pos;
		static const double turns[] = { 180, 135, 225, 90, 270, 45, 315 };
		for (int i = 0; i < turns.Size(); i++)
		{
			Vector2 off = AngleToVector(lead.Angle + turns[i], CATCH_UP_GAP);
			SetOrigin(lead.Pos + (off.X, off.Y, 0), false);
			if (TestMobjLocation() && abs(floorz - lead.Pos.Z) < 24)
			{
				SetZ(floorz);
				return;
			}
		}
		SetOrigin(was, false);
	}

	// One step of ordinary walking toward a point, or away from it.
	void CxWalk(Vector3 where, bool away = false)
	{
		seek.SetOrigin(where, false);
		let keep = target;
		target = seek;
		bFrightened = away;
		movecount--;
		if (movecount < 0 || !MonsterMove())
		{
			NewChaseDir();
		}
		bFrightened = false;
		target = keep;
		if (movedir < 8)
		{
			Angle = movedir * 45;
		}
	}

	Actor CxFindFoe()
	{
		Actor best = null;
		let all = ThinkerIterator.Create("CxSoldier");
		CxSoldier s;
		while (s = CxSoldier(all.Next()))
		{
			if (s.health > 0 && s.alerted && Distance3D(s) < SIGHT_RANGE && CheckSight(s)
				&& (best == null || Distance3D(s) < Distance3D(best)))
			{
				best = s;
			}
		}
		return best;
	}

	void CxIdle()
	{
		if (joined)
		{
			SetStateLabel("See");
		}
	}

	void CxThink()
	{
		let lead = players[0].mo;
		if (down || lead == null)
		{
			return;
		}
		if (fireWait > 0)
		{
			fireWait -= THINK_TICS;
		}
		lookWait -= THINK_TICS;
		if (foe != null && (foe.health <= 0 || !CheckSight(foe)))
		{
			foe = null;
		}
		if (foe == null && lookWait <= 0)
		{
			lookWait = 12;
			foe = CxFindFoe();
		}

		// The marine jumps, climbs and grapples; a squadmate left behind
		// for a few seconds catches up out of sight.
		double far = Distance2D(lead);
		bool behind = far > LEFT_BEHIND || (abs(lead.Pos.Z - Pos.Z) > LEFT_BEHIND_HEIGHT && foe == null);
		behindTics = behind ? behindTics + THINK_TICS : 0;
		if (behindTics > LEFT_BEHIND_TICS && lead.Pos.Z <= lead.floorz + 1)
		{
			CxCatchUp(lead);
			behindTics = 0;
			return;
		}

		if (foe != null)
		{
			Angle = AngleTo(foe);
			if (fireWait <= 0)
			{
				burstLeft = BURST;
				SetStateLabel("Fire");
			}
			return;
		}
		if (far > FOLLOW_RANGE)
		{
			CxWalk(lead.Pos);
		}
		else if (far < TOO_CLOSE)
		{
			CxWalk(lead.Pos, true);
		}
	}

	void CxShoot()
	{
		if (foe == null)
		{
			burstLeft = 0;
			return;
		}
		Vector3 from = Pos + (0, 0, Height * 0.5 + 8 + MUZZLE_RAISE);
		Vector3 aim = foe.Pos + (0, 0, foe.Height * 0.6);
		Vector2 flat = aim.XY - from.XY;
		Angle = VectorAngle(flat.X, flat.Y);
		double tilt = -VectorAngle(flat.Length(), aim.Z - from.Z);
		A_StartSound("cx/mbr", CHAN_WEAPON);
		LineAttack(Angle + frandom(-SHOT_SPREAD, SHOT_SPREAD), 8192, tilt + frandom(-SHOT_SPREAD, SHOT_SPREAD) * 0.6,
			SHOT_POWER, 'Hitscan', "CxPuff", 0, null, MUZZLE_RAISE);
		burstLeft--;
	}

	void CxAfterShot()
	{
		if (burstLeft > 0 && foe != null && foe.health > 0)
		{
			SetStateLabel("FireShot");
			return;
		}
		fireWait = random(15, 35);
	}

	States
	{
	Spawn:
		CXMA A 10 CxIdle();
		Loop;
	See:
		CXMA A 3 CxThink();
		Loop;
	Fire:
		CXMA J 4;
	FireShot:
		CXMA C 2 Bright CxShoot();
		CXMA J 3 CxAfterShot();
		Goto See;
	Down:
		CXMA K 5;
		CXMA L 5;
		CXMA E -1;
		Stop;
	Preload:
		CXPA ABCDEFGHIJKL 0;
		CXHH ABCDEFGHIJKL 0;
		Stop;
	}
}
