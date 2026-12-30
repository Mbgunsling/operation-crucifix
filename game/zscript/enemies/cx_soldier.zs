// The Merczateer soldier's brain. Troop types are numbered after the owner's
// roster designed for this game (docs/ROSTER.md); each type is a small
// class below that sets numbers and pictures and leaves the thinking here.
//
// Alone, a soldier: stays idle until he sees or hears the marine; takes cover
// the marine cannot see, at a marked cover point or behind any low barrier;
// crouches, stands to fire a burst, crouches again; stays down when rounds
// land near him; sidesteps when the marine aims at him in the open; runs from
// grenades; throws his own at the marine's last known position; and hunts for
// the marine where he last saw him, not where the marine really is.
//
// Together, a squad: one shout alerts the rest; only a third of them move at
// a time while the others give covering fire; movers pick cover that spreads
// the squad around the marine; and when most of them are dead the rest fall
// back and hold.

class CxCoverPoint : Actor
{
	CxSoldier owner;

	Default
	{
		Radius 8;
		Height 24;
		+NOBLOCKMAP
		+NOGRAVITY
	}

	States
	{
	Spawn:
		TNT1 A -1;
		Stop;
	}
}

// Where a soldier believes the marine is. He walks to this, not to the marine.
class CxSeekSpot : Actor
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

class CxSoldier : Actor
{
	const MODE_OPEN = 0;      // no cover: fight, sidestep, or hold
	const MODE_TO_COVER = 1;  // running to cover
	const MODE_IN_COVER = 2;  // crouched behind cover
	const MODE_CLOSE_IN = 3;  // going to where he last saw the marine
	const MODE_FLEE = 4;      // running from a grenade
	const MODE_SEARCH = 5;    // looking around the last known position

	const COVER_NEAREST = 0;
	const COVER_AWAY = 1;
	const COVER_FLANK = 2;

	const THINK_TICS = 2;
	const HIDE_TICS = 6;
	const STAND_HEIGHT = 56;
	const CROUCH_HEIGHT = 30;
	const SQUAD_RANGE = 1500.0;
	const ALERT_RANGE = 900.0;
	const COVER_RANGE = 700.0;
	const COVER_ARRIVE = 28.0;
	const COVER_MIN_FROM_ENEMY = 200.0;
	const COVER_SEARCH_TICS = 70;
	const COVER_GIVE_UP_TICS = 280;
	const BARRIER_REACH = 48.0;
	const FLUSHED_RANGE = 160.0;
	const FLUSHED_TICS = 70;
	const LOOK_RANGE = 640.0;     // an unalerted man notices the marine this far off
	const LOOK_ARC = 120.0;
	const HEAR_RANGE = 1100.0;    // gunfire
	const SIGHT_RANGE = 1000.0;   // an alerted man can pick him out this far off
	const CLOSE_RANGE = 200.0;    // nothing hides him this close
	const BRUSH_REACH = 30.0;     // a bush this near the line of sight is in the way
	const ONE_BUSH_RANGE = 420.0; // one bush hides him beyond this; two hide him at any range
	const HUNT_AFTER_TICS = 210;
	const SEARCH_TICS = 175;
	const SUPPRESS_FOR_TICS = 350;
	const COVER_FIRE_TICS = 140;
	const PINNED_HIT_TICS = 50;
	const PINNED_MISS_TICS = 40;
	const FALL_BACK_HEALTH = 0.35;
	const BROKEN_SHARE = 0.4;
	const RECENT_LOSS_TICS = 1575;
	const BURSTS_BEFORE_MOVE = 3;
	const FLANK_GAIN = 20.0;
	const ADVANCE_GAIN = 120.0;
	const STRAFE_INSIDE = 520.0;
	const DODGE_AIM = 4.0;
	const DODGE_PUSH = 9.0;
	const DODGE_TICS = 70;
	const DANGER_RANGE = 230.0;
	const DANGER_FUSE = 30;       // he only spots a grenade in its last second: too late to get clear of a 10 m blast
	const GRENADE_AFTER_TICS = 70;
	const GRENADE_MIN = 200.0;
	const GRENADE_MAX = 800.0;
	const GRENADE_COOLDOWN = 350;
	const SMOKE_BLOCK = 110.0;
	const BLIND_FIRE_SPREAD = 1.6;
	// The rifle is at the shoulder, above the 40-unit crates he stands behind.
	const MUZZLE_RAISE = 14.0;

	int burstSize;
	int shotPower;
	double shotSpread;
	int magSize;
	int grenadesLeft;

	property BurstSize: burstSize;
	property ShotPower: shotPower;
	property ShotSpread: shotSpread;
	property MagSize: magSize;
	property Grenades: grenadesLeft;

	int mode;
	bool alerted;
	bool fellBack;
	bool broken;
	bool crouched;
	bool adhoc;        // crouched behind a barrier he found, not a marked point
	bool blindFire;
	CxCoverPoint cover;
	CxSeekSpot seek;
	Actor danger;
	Vector3 lastKnown;
	int unseenTics;
	int hideLeft;
	int burstLeft;
	int bursts;
	int magLeft;
	int fireWait;
	int coverSearchWait;
	int flushedTics;      // just driven out of cover: no ducking behind a barrier again yet
	int moveTics;
	int searchLeft;
	int grenadeWait;
	int blindTics;
	int pinnedTics;
	int coverFireTics;
	int dodgeWait;
	int strafeLeft;
	int strafeSign;
	int diedAt;

	Default
	{
		Monster;
		Radius 16;
		Height 56;
		Scale 0.5;
		Mass 100;
		+FLOORCLIP
		BloodType "CxBlood";
	}

	override void PostBeginPlay()
	{
		Super.PostBeginPlay();
		magLeft = magSize;
		strafeSign = 1;
		// No remembered direction, or his first steps avoid "turning round"
		// and he walks away from the fight.
		movedir = 8;
		seek = CxSeekSpot(Spawn("CxSeekSpot", Pos));
	}

	Vector2 stepFrom;
	int stepTics;

	override void Tick()
	{
		Super.Tick();
		// walk frames (F G H I) while moving in the open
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
		if (blindTics > 0) { blindTics--; }
		if (grenadeWait > 0) { grenadeWait--; }
		if (fireWait > 0) { fireWait--; }
		if (coverSearchWait > 0) { coverSearchWait--; }
		if (flushedTics > 0) { flushedTics--; }
		if (pinnedTics > 0) { pinnedTics--; }
		if (coverFireTics > 0) { coverFireTics--; }
		if (dodgeWait > 0) { dodgeWait--; }
	}

	// A soldier never turns on his own side, and their stray rounds and
	// grenades do not hurt each other.
	override bool OkayToSwitchTarget(Actor other)
	{
		return !(other is "CxSoldier") && Super.OkayToSwitchTarget(other);
	}

	override int DamageMobj(Actor inflictor, Actor source, int damage, Name mod, int flags, double angle)
	{
		if (source is "CxSoldier" && source != self)
		{
			return 0;
		}
		pinnedTics = max(pinnedTics, PINNED_HIT_TICS);
		return Super.DamageMobj(inflictor, source, damage, mod, flags, angle);
	}

	override void Die(Actor source, Actor inflictor, int dmgflags, Name MeansOfDeath)
	{
		diedAt = level.time;
		CxLeaveCover();
		if (seek != null)
		{
			seek.Destroy();
		}
		Super.Die(source, inflictor, dmgflags, MeansOfDeath);
		CxSquadLoss();
	}

	// ---- Senses ----------------------------------------------------------

	// Sight, but not through smoke or chaff, and not while blinded.
	bool CxSees(Actor who)
	{
		if (who == null || blindTics > 0 || !CheckSight(who))
		{
			return false;
		}
		Vector2 a = Pos.XY;
		Vector2 ab = who.Pos.XY - a;
		double span = ab dot ab;
		double far = sqrt(span);
		if (far > SIGHT_RANGE)
		{
			return false;
		}
		if (far > CLOSE_RANGE)
		{
			// Scrub between them hides the marine.
			int brush = 0;
			Vector2 mid = a + ab * 0.5;
			let near = BlockThingsIterator.CreateFromPos(mid.X, mid.Y, Pos.Z, 64, far * 0.5 + 32, false);
			while (near.Next())
			{
				if (!(near.thing is "CxBush"))
				{
					continue;
				}
				double at = ((near.thing.Pos.XY - a) dot ab) / span;
				if (at > 0.08 && at < 1 && (a + ab * at - near.thing.Pos.XY).Length() < BRUSH_REACH)
				{
					brush++;
				}
			}
			if (brush > 1 || (brush == 1 && far > ONE_BUSH_RANGE))
			{
				return false;
			}
		}
		let clouds = ThinkerIterator.Create("CxShotSmoke");
		CxShotSmoke cloud;
		while (cloud = CxShotSmoke(clouds.Next()))
		{
			if (cloud.puffs < 1)
			{
				continue;
			}
			double along = span > 0 ? clamp(((cloud.Pos.XY - a) dot ab) / span, 0, 1) : 0;
			if ((a + ab * along - cloud.Pos.XY).Length() < SMOKE_BLOCK)
			{
				return false;
			}
		}
		return true;
	}

	void CxKnow(Vector3 where)
	{
		lastKnown = where;
		if (seek != null)
		{
			seek.SetOrigin(where, false);
		}
	}

	// Looks for the marine and remembers where he was.
	// An idle man looking and listening. He hears gunfire, not footsteps, and
	// scrub hides the marine from him.
	void CxLook()
	{
		A_LookEx(LOF_NOJUMP, 0, LOOK_RANGE, HEAR_RANGE, LOOK_ARC);
		if (target == null)
		{
			return;
		}
		bool heard = CurSector.SoundTarget == target && Distance3D(target) < HEAR_RANGE;
		CurSector.SoundTarget = null;      // a shot is heard once, not remembered for ever
		LastHeard = null;
		if (heard || CxSees(target))
		{
			SetStateLabel("See");
			return;
		}
		target = null;
	}

	bool CxNotice()
	{
		if (CxSees(target))
		{
			CxKnow(target.Pos);
			unseenTics = 0;
			return true;
		}
		unseenTics += THINK_TICS;
		return false;
	}

	void CxCallout(String words)
	{
		A_StartSound("cx/callout", CHAN_VOICE);
	}

	bool CxInSquad(CxSoldier other)
	{
		return other != self && other.health > 0 && other.alerted && Distance3D(other) < SQUAD_RANGE;
	}

	// Passes the marine's position to every idle soldier in earshot.
	void CxAlertSquad()
	{
		let all = ThinkerIterator.Create("CxSoldier");
		CxSoldier other;
		while (other = CxSoldier(all.Next()))
		{
			if (other == self || other.health <= 0 || other.target != null
				|| Distance3D(other) > ALERT_RANGE)
			{
				continue;
			}
			other.target = target;
			other.CxKnow(lastKnown);
			other.alerted = true;
			other.SetStateLabel("See");
		}
	}

	// Called when this soldier dies. The nearest man reports it; if too few
	// of the squad are left, the survivors break and fall back.
	void CxSquadLoss()
	{
		int living = 0;
		int dead = 0;
		CxSoldier nearest = null;
		let all = ThinkerIterator.Create("CxSoldier");
		CxSoldier other;
		while (other = CxSoldier(all.Next()))
		{
			if (Distance3D(other) > SQUAD_RANGE)
			{
				continue;
			}
			if (other.health <= 0)
			{
				// Only men lost in this fight count, not old bodies.
				dead += level.time - other.diedAt < RECENT_LOSS_TICS;
				continue;
			}
			living++;
			if (nearest == null || Distance3D(other) < Distance3D(nearest))
			{
				nearest = other;
			}
		}
		if (nearest == null)
		{
			return;
		}
		bool breaks = living + dead >= 3 && living <= (living + dead) * BROKEN_SHARE;
		nearest.CxCallout(breaks ? "Fall back! Fall back!" : "Man down!");
		if (!breaks)
		{
			return;
		}
		all = ThinkerIterator.Create("CxSoldier");
		while (other = CxSoldier(all.Next()))
		{
			if (other.health > 0 && Distance3D(other) < SQUAD_RANGE && !other.broken)
			{
				other.broken = true;
				other.coverSearchWait = 0;
				if (other.mode == MODE_CLOSE_IN || other.mode == MODE_SEARCH)
				{
					other.mode = MODE_OPEN;
				}
			}
		}
	}

	void CxBlind(int tics)
	{
		if (health <= 0)
		{
			return;
		}
		blindTics = max(blindTics, tics);
		SetStateLabel("Blind");
	}

	// A round from the marine landed close by.
	void CxSuppress()
	{
		pinnedTics = max(pinnedTics, PINNED_MISS_TICS);
	}

	// ---- Squad roles -----------------------------------------------------

	// Only a third of the squad is on the move at once.
	bool CxMayMove()
	{
		int squad = 1;
		int movers = 0;
		let all = ThinkerIterator.Create("CxSoldier");
		CxSoldier other;
		while (other = CxSoldier(all.Next()))
		{
			if (!CxInSquad(other))
			{
				continue;
			}
			squad++;
			if (other.mode == MODE_TO_COVER || other.mode == MODE_CLOSE_IN || other.mode == MODE_SEARCH)
			{
				movers++;
			}
		}
		return movers < max(1, squad / 3);
	}

	bool CxMoverNearby()
	{
		let all = ThinkerIterator.Create("CxSoldier");
		CxSoldier other;
		while (other = CxSoldier(all.Next()))
		{
			if (CxInSquad(other) && (other.mode == MODE_TO_COVER || other.mode == MODE_CLOSE_IN))
			{
				return true;
			}
		}
		return false;
	}

	// Asks the nearest man in cover to keep the marine's head down.
	void CxAskCoveringFire()
	{
		CxSoldier best = null;
		let all = ThinkerIterator.Create("CxSoldier");
		CxSoldier other;
		while (other = CxSoldier(all.Next()))
		{
			if (CxInSquad(other) && other.mode == MODE_IN_COVER
				&& (best == null || Distance3D(other) < Distance3D(best)))
			{
				best = other;
			}
		}
		if (best != null)
		{
			best.coverFireTics = COVER_FIRE_TICS;
			best.hideLeft = min(best.hideLeft, 12);
			best.CxCallout("Covering!");
		}
	}

	// How far round the marine a spot is from the nearest squadmate, in
	// degrees. A big number means the squad is spread around him.
	double CxSeparation(Vector2 spot)
	{
		double mine = VectorAngle(spot.X - lastKnown.X, spot.Y - lastKnown.Y);
		double best = 180;
		bool any = false;
		let all = ThinkerIterator.Create("CxSoldier");
		CxSoldier other;
		while (other = CxSoldier(all.Next()))
		{
			if (!CxInSquad(other))
			{
				continue;
			}
			any = true;
			Vector2 where = other.cover != null ? other.cover.Pos.XY : other.Pos.XY;
			best = min(best, abs(DeltaAngle(mine, VectorAngle(where.X - lastKnown.X, where.Y - lastKnown.Y))));
		}
		return any ? best : 90;
	}

	// ---- Cover -----------------------------------------------------------

	void CxCrouch(bool down)
	{
		crouched = down;
		A_SetSize(-1, down ? CROUCH_HEIGHT : STAND_HEIGHT);
	}

	void CxLeaveCover()
	{
		if (cover != null)
		{
			cover.owner = null;
			cover = null;
		}
		adhoc = false;
		CxCrouch(false);
	}

	// Claims a free cover point the marine cannot see.
	//   COVER_NEAREST: the closest one.
	//   COVER_AWAY:    further from the marine, for falling back.
	//   COVER_FLANK:   one that spreads the squad round the marine or gets
	//                  closer to him; none if nothing is better than here.
	bool CxFindCover(int kind)
	{
		coverSearchWait = COVER_SEARCH_TICS;
		double hereToEnemy = (lastKnown.XY - Pos.XY).Length();
		double hereSpread = CxSeparation(Pos.XY);
		let all = ThinkerIterator.Create("CxCoverPoint");
		CxCoverPoint point;
		CxCoverPoint best = null;
		double bestScore = 0;
		while (point = CxCoverPoint(all.Next()))
		{
			if (point == cover || (point.owner != null && point.owner != self && point.owner.health > 0))
			{
				continue;
			}
			double toMe = Distance2D(point);
			double toEnemy = (lastKnown.XY - point.Pos.XY).Length();
			if (toMe > COVER_RANGE || toEnemy < COVER_MIN_FROM_ENEMY || abs(point.Pos.Z - Pos.Z) > 48
				|| point.CheckSight(target))
			{
				continue;
			}
			double score = toMe;
			if (kind == COVER_AWAY)
			{
				score = toMe - toEnemy;
			}
			else if (kind == COVER_FLANK)
			{
				double spread = CxSeparation(point.Pos.XY);
				double gain = hereToEnemy - toEnemy;
				if (spread < hereSpread + FLANK_GAIN && gain < ADVANCE_GAIN)
				{
					continue;
				}
				score = toMe * 0.3 - spread * 3 - gain * 0.5;
			}
			if (best == null || score < bestScore)
			{
				best = point;
				bestScore = score;
			}
		}
		if (best == null)
		{
			return false;
		}
		CxLeaveCover();
		cover = best;
		cover.owner = self;
		mode = MODE_TO_COVER;
		moveTics = 0;
		return true;
	}

	// A low barrier between him and the marine: something to crouch behind
	// that he can still fire over when standing.
	virtual bool CxBarrierAhead()
	{
		FLineTraceData hit;
		LineTrace(AngleTo(target), Radius + BARRIER_REACH, 0, TRF_THRUACTORS, 20, data: hit);
		return hit.HitType == TRACE_HitWall && hit.HitLine != null && hit.HitLine.sidedef[1] != null;
	}

	void CxTakeCover()
	{
		mode = MODE_IN_COVER;
		bursts = 0;
		hideLeft = random(10, 30);
		CxCrouch(true);
		SetStateLabel("Hide");
	}

	// ---- Movement --------------------------------------------------------

	void CxFaceMove()
	{
		if (movedir < 8)
		{
			Angle = movedir * 45;
		}
	}

	// One step of ordinary monster walking toward any actor, or away from it.
	void CxWalkToward(Actor spot, bool away = false)
	{
		let keep = target;
		target = spot;
		bFrightened = away;
		movecount--;
		if (movecount < 0 || !MonsterMove())
		{
			NewChaseDir();
		}
		bFrightened = false;
		target = keep;
		CxFaceMove();
	}

	// Between bursts in the open: close the distance if far, otherwise move
	// sideways so he is never a standing target.
	void CxStrafe()
	{
		if (Distance2D(target) > STRAFE_INSIDE)
		{
			CxWalkToward(target);
			return;
		}
		strafeLeft--;
		if (strafeLeft <= 0)
		{
			strafeSign = random(0, 1) ? 1 : -1;
			strafeLeft = random(10, 25);
		}
		double way = (AngleTo(target) + 90 * strafeSign) % 360;
		if (way < 0)
		{
			way += 360;
		}
		movedir = int((way + 22.5) / 45) % 8;
		if (!MonsterMove())
		{
			strafeSign = -strafeSign;
		}
		A_FaceTarget();
	}

	// A sidestep when the marine's aim is on him.
	void CxTryDodge()
	{
		if (dodgeWait > 0 || target.player == null
			|| abs(DeltaAngle(target.Angle, target.AngleTo(self))) > DODGE_AIM || random(0, 2) != 0)
		{
			return;
		}
		Vel.XY += AngleToVector(AngleTo(target) + (random(0, 1) ? 90 : -90), DODGE_PUSH);
		dodgeWait = DODGE_TICS;
	}

	// ---- Grenades --------------------------------------------------------

	// A live grenade close by that he can see. His own side's count only
	// once they have landed, or he would run from his own throw.
	Actor CxFindDanger()
	{
		let all = ThinkerIterator.Create("CxGrenade");
		CxGrenade g;
		while (g = CxGrenade(all.Next()))
		{
			bool harmful = g is "CxShotFrag" || g is "CxShotConc" || g is "CxShotPlasma" || g is "CxShotEnemyFrag";
			if (!harmful || g.fuse <= 0 || g.fuse > DANGER_FUSE || Distance3D(g) > DANGER_RANGE)
			{
				continue;
			}
			if (g is "CxShotEnemyFrag" && g.Vel.Length() > 6)
			{
				continue;
			}
			if (CheckSight(g))
			{
				return g;
			}
		}
		return null;
	}

	// Returns true when he has just started to run.
	bool CxCheckDanger()
	{
		if (mode == MODE_FLEE)
		{
			return false;
		}
		let found = CxFindDanger();
		if (found == null)
		{
			return false;
		}
		danger = found;
		CxLeaveCover();
		mode = MODE_FLEE;
		CxCallout("Grenade!");
		return true;
	}

	bool CxTryGrenade()
	{
		double range = (lastKnown.XY - Pos.XY).Length();
		if (grenadesLeft < 1 || grenadeWait > 0 || unseenTics < GRENADE_AFTER_TICS
			|| range < GRENADE_MIN || range > GRENADE_MAX)
		{
			return false;
		}
		let thrown = CxShotEnemyFrag(Spawn("CxShotEnemyFrag", Pos + (0, 0, 44)));
		if (thrown == null)
		{
			return false;
		}
		// A lob that lands on the last known position.
		double flight = clamp(range / 14, 20, 45);
		Vector2 flat = (lastKnown.XY - Pos.XY) / flight;
		double drop = lastKnown.Z - (Pos.Z + 44);
		thrown.target = self;
		thrown.Vel = (flat.X, flat.Y, drop / flight + 0.5 * thrown.GetGravity() * flight);
		grenadesLeft--;
		grenadeWait = GRENADE_COOLDOWN;
		CxCallout("Grenade out!");
		return true;
	}

	// ---- The brain: on his feet ------------------------------------------

	bool CxOutOfFight(Actor who)
	{
		let mate = CxMarine(who);
		return who == null || who.health <= 0 || (mate != null && mate.down);
	}

	virtual void CxThink()
	{
		if (CxOutOfFight(target))
		{
			target = null;
			alerted = false;
			CxLeaveCover();
			mode = MODE_OPEN;
			SetStateLabel("Spawn");
			return;
		}
		if (blindTics > 0)
		{
			SetStateLabel("Blind");
			return;
		}
		if (!alerted)
		{
			alerted = true;
			fireWait = max(fireWait, random(22, 40));    // a moment to react before the first burst
			CxKnow(target.Pos);
			CxCallout("Contact!");
			CxAlertSquad();
		}
		CxCheckDanger();
		bool sees = CxNotice();

		if (mode == MODE_FLEE)
		{
			if (danger == null || Distance3D(danger) > DANGER_RANGE * 1.4)
			{
				danger = null;
				mode = MODE_OPEN;
				coverSearchWait = 0;
			}
			else
			{
				CxWalkToward(danger, true);
				return;
			}
		}
		if (!fellBack && health < SpawnHealth() * FALL_BACK_HEALTH)
		{
			fellBack = true;
			if (CxFindCover(COVER_AWAY))
			{
				CxCallout("Falling back!");
			}
		}
		if (mode == MODE_IN_COVER)
		{
			CxTakeCover();
			return;
		}
		if (mode == MODE_TO_COVER)
		{
			moveTics += THINK_TICS;
			if (cover == null || moveTics > COVER_GIVE_UP_TICS)
			{
				CxLeaveCover();
				mode = MODE_OPEN;
			}
			else if (Distance2D(cover) < COVER_ARRIVE)
			{
				CxTakeCover();
				return;
			}
			else
			{
				CxWalkToward(cover);
				return;
			}
		}
		if (mode == MODE_CLOSE_IN)
		{
			if (sees || broken)
			{
				mode = MODE_OPEN;
			}
			else if (Distance2D(seek) < 56)
			{
				mode = MODE_SEARCH;
				searchLeft = SEARCH_TICS;
				CxCallout("Lost him!");
				return;
			}
			else
			{
				if (!CxTryGrenade())
				{
					CxWalkToward(seek);
				}
				return;
			}
		}
		if (mode == MODE_SEARCH)
		{
			searchLeft -= THINK_TICS;
			if (sees || searchLeft <= 0)
			{
				mode = MODE_OPEN;
				coverSearchWait = 0;
			}
			else
			{
				movecount--;
				if (movecount < 0 || !MonsterMove())
				{
					RandomChaseDir();
				}
				CxFaceMove();
				return;
			}
		}

		// In the open.
		if (cover == null && coverSearchWait <= 0 && CxFindCover(broken ? COVER_AWAY : COVER_NEAREST))
		{
			return;
		}
		if (sees)
		{
			if (flushedTics <= 0 && CxBarrierAhead())
			{
				adhoc = true;
				CxTakeCover();
				return;
			}
			CxTryDodge();
			if (fireWait <= 0)
			{
				blindFire = false;
				burstLeft = burstSize;
				SetStateLabel("Fire");
				return;
			}
			CxStrafe();
			return;
		}
		if (CxTryGrenade())
		{
			return;
		}
		if (!broken && unseenTics > GRENADE_AFTER_TICS && CxMayMove())
		{
			mode = MODE_CLOSE_IN;
			CxCallout("Moving up!");
			CxAskCoveringFire();
			return;
		}
		// Hold, watching where the marine was.
		Angle = AngleTo(seek);
	}

	// ---- The brain: crouched in cover -------------------------------------

	void CxHideThink()
	{
		if (CxOutOfFight(target) || (cover == null && !adhoc))
		{
			CxLeaveCover();
			mode = MODE_OPEN;
			SetStateLabel("See");
			return;
		}
		if (CxCheckDanger())
		{
			SetStateLabel("See");
			return;
		}
		// Flushed out: the marine can see him crouched, or is on top of him.
		if (CheckSight(target) || Distance2D(target) < FLUSHED_RANGE)
		{
			// He must fight in the open for a moment. Without this wait he
			// ducked behind the same barrier at once, was flushed again, and so
			// on within one tick until the game ran out of stack.
			CxLeaveCover();
			mode = MODE_OPEN;
			coverSearchWait = 0;
			flushedTics = FLUSHED_TICS;
			SetStateLabel("See");
			return;
		}
		unseenTics += HIDE_TICS;
		if (pinnedTics > 0)
		{
			hideLeft = max(hideLeft, 12);
			return;
		}
		hideLeft -= HIDE_TICS;
		if (hideLeft > 0)
		{
			return;
		}

		// Stand up and look.
		CxCrouch(false);
		Angle = AngleTo(seek);
		bool mayMove = !broken && CxMayMove();
		if (CxSees(target))
		{
			CxKnow(target.Pos);
			unseenTics = 0;
			bursts++;
			if (bursts > BURSTS_BEFORE_MOVE && mayMove && CxFindCover(COVER_FLANK))
			{
				CxCallout("Moving!");
				CxAskCoveringFire();
				SetStateLabel("See");
				return;
			}
			blindFire = false;
			burstLeft = burstSize;
			SetStateLabel("Fire");
			return;
		}
		if (CxTryGrenade())
		{
			// Thrown; duck again below.
		}
		else if (mayMove && CxFindCover(COVER_FLANK))
		{
			CxCallout("Moving!");
			CxAskCoveringFire();
			SetStateLabel("See");
			return;
		}
		else if (mayMove && unseenTics > HUNT_AFTER_TICS)
		{
			CxLeaveCover();
			mode = MODE_CLOSE_IN;
			CxCallout("Moving up!");
			CxAskCoveringFire();
			SetStateLabel("See");
			return;
		}
		else if (unseenTics < SUPPRESS_FOR_TICS && (coverFireTics > 0 || CxMoverNearby() || random(0, 2) == 0))
		{
			// Fire at where the marine was, to keep him down.
			blindFire = true;
			burstLeft = burstSize;
			SetStateLabel("Fire");
			return;
		}
		hideLeft = coverFireTics > 0 ? random(12, 30) : random(30, 70);
		CxCrouch(true);
	}

	// ---- Shooting --------------------------------------------------------

	// Soldiers fire visible rounds that take time to arrive, so moving and cover both work.
	double roundSpeed;
	property RoundSpeed: roundSpeed;

	void CxFireRound(Vector3 from, double ang, double tilt, int power, double speed, double reach = 0)
	{
		let b = CxEnemyRound(Spawn("CxEnemyRound", from, ALLOW_REPLACE));
		if (b == null)
		{
			return;
		}
		b.target = self;
		b.hitPower = power;
		b.Angle = ang;
		b.Pitch = tilt;
		b.Vel = (cos(ang) * cos(tilt), sin(ang) * cos(tilt), -sin(tilt)) * speed;
		b.life = reach > 0 ? int(reach / speed) : 140;
	}

	virtual void CxShoot()
	{
		Vector3 aim = lastKnown + (0, 0, 36);
		double scatter = shotSpread * BLIND_FIRE_SPREAD;
		if (!blindFire && target != null)
		{
			aim = target.Pos + (0, 0, target.Height * 0.6);
			scatter = shotSpread;
			// He leads a moving target by half: a steady strafe is hit sometimes, a change of direction is not.
			aim.XY += target.Vel.XY * ((aim.XY - Pos.XY).Length() / roundSpeed) * 0.5;
		}
		Vector3 from = Pos + (0, 0, Height * 0.5 + 8 + MUZZLE_RAISE);
		Vector2 flat = aim.XY - from.XY;
		Angle = VectorAngle(flat.X, flat.Y);
		double tilt = -VectorAngle(flat.Length(), aim.Z - from.Z);
		A_StartSound("cx/enemyfire", CHAN_WEAPON);
		CxFireRound(from, Angle + frandom(-scatter, scatter) * 0.6, tilt + frandom(-scatter, scatter) * 0.4, shotPower, roundSpeed);
		magLeft--;
		burstLeft--;
	}

	void CxAfterShot()
	{
		if (magLeft <= 0)
		{
			CxCallout("Reloading!");
			if (mode == MODE_IN_COVER)
			{
				CxCrouch(true);
			}
			SetStateLabel("Reload");
			return;
		}
		if (burstLeft > 0 && (blindFire || CxSees(target)))
		{
			SetStateLabel("FireShot");
			return;
		}
		CxEndBurst();
	}

	void CxEndBurst()
	{
		fireWait = random(20, 45);
		if (mode == MODE_IN_COVER)
		{
			hideLeft = coverFireTics > 0 ? random(12, 30) : random(35, 80);
			CxCrouch(true);
			SetStateLabel("Hide");
		}
		else
		{
			SetStateLabel("See");
		}
	}

	void CxReloaded()
	{
		magLeft = magSize;
		CxEndBurst();
	}
}

// Merczateer 6: the common rifleman (owner, 2026-12-28).
class CxTrooper : CxSoldier
{
	Default
	{
		Health 60;
		Speed 11;
		PainChance 110;
		PainSound "cx/stab";
		DeathSound "cx/stab";
		CxSoldier.RoundSpeed 62;
		CxSoldier.BurstSize 3;
		CxSoldier.ShotPower 4;
		CxSoldier.ShotSpread 7.5;
		CxSoldier.MagSize 30;
		CxSoldier.Grenades 1;
	}

	States
	{
	Spawn:
		// At night, in forest: see CxLook.
		CXTP A 10 CxLook();
		Loop;
	See:
		CXTP A 2 CxThink();
		Loop;
	Hide:
		CXTP B 6 CxHideThink();
		Loop;
	Fire:
		CXTP J 8;
	FireShot:
		CXTP C 2 Bright CxShoot();
		CXTP J 3 CxAfterShot();
		Goto See;
	Reload:
		CXTP B 80;
		CXTP B 0 CxReloaded();
		Goto See;
	Blind:
		CXTP D 6;
		CXTP D 0 A_JumpIf(blindTics > 0, "Blind");
		Goto See;
	Pain:
		CXTP D 3;
		CXTP D 3 A_Pain();
		Goto See;
	Death:
		CXTP K 5 A_Scream();
		CXTP L 5 A_NoBlocking();
		CXTP E -1;
		Stop;
	}
}

// PROPOSAL by Claude (owner's clearance, 2026-12-28), not the
// owner's word: a heavy gunner who holds a room. Slow, tough, long bursts
// from a belt, no grenades. The owner may change any of it.
class CxGunner : CxTrooper
{
	Default
	{
		Health 170;
		Speed 7;
		PainChance 40;
		CxSoldier.RoundSpeed 56;
		CxSoldier.BurstSize 9;
		CxSoldier.ShotPower 4;
		CxSoldier.ShotSpread 9.0;
		CxSoldier.MagSize 100;
		CxSoldier.Grenades 0;
	}

	override void PostBeginPlay()
	{
		Super.PostBeginPlay();
		sprite = GetSpriteIndex("CXGN");
	}

	override void Tick()
	{
		Super.Tick();
		sprite = GetSpriteIndex("CXGN");
	}

	States
	{
	Preload:
		CXGN ABCDEFGHIJKL 0;
		Stop;
	}
}


// Special forces: fast, accurate, suppressed carbine, two grenades. Role and numbers are Claude's design (owner, 2026-12-29: "design the enemy variety").
class CxRaider : CxTrooper
{
	Default
	{
		Health 50;
		Speed 15;
		PainChance 90;
		CxSoldier.RoundSpeed 72;
		CxSoldier.BurstSize 4;
		CxSoldier.ShotPower 4;
		CxSoldier.ShotSpread 5.0;
		CxSoldier.MagSize 30;
		CxSoldier.Grenades 2;
	}

	override void PostBeginPlay()
	{
		Super.PostBeginPlay();
		sprite = GetSpriteIndex("CXRD");
	}

	override void Tick()
	{
		Super.Tick();
		sprite = GetSpriteIndex("CXRD");
	}

	States
	{
	Preload:
		CXRD ABCDEFGHIJKL 0;
		Stop;
	}
}

// Assault: shotgun, closes fast, hits hard up close, wild at range. Role and numbers are Claude's design (owner, 2026-12-29: "design the enemy variety").
class CxBreacher : CxTrooper
{
	Default
	{
		Health 85;
		Speed 14;
		PainChance 70;
		CxSoldier.BurstSize 1;
		CxSoldier.ShotPower 16;
		CxSoldier.ShotSpread 10.0;
		CxSoldier.MagSize 6;
		CxSoldier.Grenades 0;
	}

	const RUSH_RANGE = 240;

	// No cover, no waiting: he runs straight at the marine and fires when close.
	override void CxThink()
	{
		if (target == null || !alerted || blindTics > 0 || CxOutOfFight(target))
		{
			Super.CxThink();
			return;
		}
		CxCheckDanger();
		if (mode == MODE_FLEE)
		{
			Super.CxThink();
			return;
		}
		bool sees = CxNotice();
		if (mode != MODE_OPEN)
		{
			CxLeaveCover();
			mode = MODE_OPEN;
		}
		double far = Distance2D(target);
		if (sees && far < RUSH_RANGE && fireWait <= 0)
		{
			if (magLeft <= 0)
			{
				SetStateLabel("Reload");
				return;
			}
			burstLeft = 1;
			blindFire = false;
			SetStateLabel("Fire");
			return;
		}
		if (fireWait > 22)
		{
			fireWait = 22;
		}
		CxWalkToward(target);
		if (far > 420)
		{
			CxWalkToward(target);
		}
	}

	// Seven pellets in a cone.
	override void CxShoot()
	{
		if (target == null)
		{
			Super.CxShoot();
			return;
		}
		Vector3 aim = target.Pos + (0, 0, target.Height * 0.6);
		Vector3 from = Pos + (0, 0, Height * 0.5 + 8 + MUZZLE_RAISE);
		Vector2 flat = aim.XY - from.XY;
		Angle = VectorAngle(flat.X, flat.Y);
		double tilt = -VectorAngle(flat.Length(), aim.Z - from.Z);
		A_StartSound("cx/enemyfire", CHAN_WEAPON, 0, 1.0, ATTN_NORM, 0.7);
		for (int i = 0; i < 7; i++)
		{
			CxFireRound(from, Angle + frandom(-7.5, 7.5), tilt + frandom(-4, 4), 3, 44, 1400);
		}
		magLeft--;
		burstLeft--;
	}

	override void PostBeginPlay()
	{
		Super.PostBeginPlay();
		sprite = GetSpriteIndex("CXBR");
	}

	override void Tick()
	{
		Super.Tick();
		sprite = GetSpriteIndex("CXBR");
	}

	States
	{
	Preload:
		CXBR ABCDEFGHIJKL 0;
		Stop;
	}
}

// Marksman: slow single shots that hurt, from high ground. Role and numbers are Claude's design (owner, 2026-12-29: "design the enemy variety").
class CxMarksman : CxTrooper
{
	Default
	{
		Health 45;
		Speed 8;
		PainChance 140;
		CxSoldier.RoundSpeed 130;
		CxSoldier.BurstSize 1;
		CxSoldier.ShotPower 20;
		CxSoldier.ShotSpread 1.6;
		CxSoldier.MagSize 5;
		CxSoldier.Grenades 0;
	}

	override void PostBeginPlay()
	{
		Super.PostBeginPlay();
		sprite = GetSpriteIndex("CXMK");
	}

	override void Tick()
	{
		Super.Tick();
		sprite = GetSpriteIndex("CXMK");
	}

	States
	{
	Preload:
		CXMK ABCDEFGHIJKL 0;
		Stop;
	}
}

// The soldiers' own frag grenade: weaker than the marine's, same three-second
// fuse, so there is time to move.
// A soldier's bullet in flight.
class CxEnemyRound : Actor
{
	int hitPower;
	int life;

	Default
	{
		Radius 3;
		Height 4;
		Projectile;
		+BRIGHT
		+FORCEXYBILLBOARD
		+BLOODSPLATTER
		RenderStyle "Add";
		Scale 0.3;
		Alpha 0.95;
		DamageFunction (hitPower);
		DamageType "Hitscan";
	}

	override void Tick()
	{
		Super.Tick();
		if (--life < 0 && InStateSequence(CurState, SpawnState))
		{
			Destroy();
		}
	}

	States
	{
	Spawn:
		CXPF A -1;
		Stop;
	Death:
		TNT1 A 0 A_SpawnItemEx("CxPuff");
		Stop;
	}
}

// The heavy's shoulder rocket: slow enough to sidestep, with a small blast.
class CxHeavyRocket : Actor
{
	Default
	{
		Radius 6;
		Height 8;
		Speed 15;
		Damage 0;
		Projectile;
		DamageType "Blast";
	}

	States
	{
	Spawn:
		CXRK A 1 Bright A_SpawnItemEx("CxTrailPuff", -10, 0, 0, 0, 0, 0.3);
		Loop;
	Death:
		CXEX A 0 A_StartSound("cx/boom", CHAN_BODY);
		CXEX A 0 A_SetScale(1.4);
		CXEX A 6 Bright A_Explode(34, 112);
		CXEX A 5 Bright A_SetRenderStyle(0.5, STYLE_Translucent);
		Stop;
	}
}

class CxShotEnemyFrag : CxGrenade
{
	const BLAST_POWER = 70;
	const BLAST_REACH = 160;

	States
	{
	Spawn:
		CXGR A -1;
		Stop;
	Boom:
		CXEX A 0 A_StartSound("cx/boom", CHAN_BODY);
		CXEX A 5 Bright A_Explode(BLAST_POWER, BLAST_REACH);
		CXEX A 5 Bright A_SetRenderStyle(0.5, STYLE_Translucent);
		Stop;
	}
}

class CxBlood : Actor
{
	Default
	{
		+NOBLOCKMAP
		+NOGRAVITY
	}

	States
	{
	Spawn:
		CXBL A 4;
		Stop;
	}
}

// Armour. The marine drops in a vest worth 50 points; each plate adds 25, to
// 100. Armour takes half of every hit until it is used up.
class CxVest : BasicArmorPickup
{
	Default
	{
		Armor.SaveAmount 50;
		Armor.SavePercent 50;
	}
}

class CxPlate : BasicArmorBonus
{
	Default
	{
		Armor.SaveAmount 25;
		Armor.MaxSaveAmount 100;
		Armor.SavePercent 50;
		Inventory.PickupMessage "";
		Inventory.PickupSound "cx/pickup";
	}

	States
	{
	Spawn:
		CXPK H -1;
		Stop;
	}
}

class CxMedkit : Health
{
	Default
	{
		Inventory.Amount 25;
		Inventory.MaxAmount 100;
		Inventory.PickupMessage "";
		Inventory.PickupSound "cx/pickup";
	}

	States
	{
	Spawn:
		CXPK G -1;
		Stop;
	}
}

// The Merczateer heavy: the mini-boss on the dish. Armour shrugs off most of a
// bullet; blast gets through. Carries a machine gun and a bag of grenades.
// The Merczateer heavy (E1M3). Design by Claude (owner, 2026-12-31: "an insanely boring
// bullet sponge"). He is a pattern to read, not a health bar to drain:
//   - his gun OVERHEATS after about 45 rounds; while it vents he stands still, steams and
//     takes double damage. That is the opening.
//   - every few seconds he plants and fires three slow ROCKETS in a fan: sidestep them.
//   - below half health he CHARGES when you are close, and the slam throws you back.
// Bullets do 60% to his plate outside the vent; blast always does full damage.
class CxHeavy : CxGunner
{
	const HEAT_LIMIT = 45;
	const VENT_TICS = 110;
	const ROCKET_EVERY = 230;
	const ROCKET_WINDUP = 28;
	const CHARGE_EVERY = 300;
	const CHARGE_RANGE = 560.0;
	const CHARGE_TICS = 40;
	const SLAM_REACH = 76.0;
	const SLAM_DAMAGE = 28;

	int heat;
	int ventTics;
	int rocketWait;
	int rocketWindup;
	int chargeWait;
	int chargeTics;

	Default
	{
		Health 800;
		Speed 6;
		PainChance 0;
		Scale 1.25;
		CxSoldier.BurstSize 15;
		CxSoldier.ShotPower 4;
		CxSoldier.ShotSpread 7.0;
		CxSoldier.MagSize 150;
		CxSoldier.Grenades 0;
		CxSoldier.RoundSpeed 50;
	}

	override void PostBeginPlay()
	{
		Super.PostBeginPlay();
		rocketWait = 120;
		chargeWait = 150;
	}

	override void CxShoot()
	{
		Super.CxShoot();
		if (++heat >= HEAT_LIMIT)
		{
			heat = 0;
			ventTics = VENT_TICS;
			A_StartSound("cx/hiss", CHAN_VOICE, 0, 1.0, ATTN_NONE);
			SetStateLabel("Vent");
		}
	}

	override int DamageMobj(Actor inflictor, Actor source, int damage, Name mod, int flags, double angle)
	{
		if (ventTics > 0)
		{
			damage *= 2;
		}
		else if (mod != 'Blast')
		{
			damage = max(1, damage * 3 / 5);
		}
		return Super.DamageMobj(inflictor, source, damage, mod, flags, angle);
	}

	override void Tick()
	{
		Super.Tick();
		if (health <= 0 || !alerted || target == null || isFrozen())
		{
			return;
		}
		double range = Distance2D(target);
		if (ventTics > 0)
		{
			ventTics--;
			Vel.XY = (0, 0);
			if (ventTics % 3 == 0)
			{
				A_SpawnItemEx("CxMuzzleSmoke", frandom(-14, 14), frandom(-14, 14), Height * frandom(0.5, 1.0), 0, 0, frandom(1, 2.5));
			}
			return;
		}
		if (chargeTics > 0)
		{
			chargeTics--;
			A_FaceTarget();
			VelFromAngle(13, Angle);
			if (range < SLAM_REACH)
			{
				chargeTics = 0;
				target.DamageMobj(self, self, SLAM_DAMAGE, 'Melee');
				target.Vel += (cos(Angle), sin(Angle), 0) * 16 + (0, 0, 7);
				A_StartSound("cx/stab", CHAN_BODY);
			}
			return;
		}
		if (rocketWindup > 0)
		{
			Vel.XY = (0, 0);
			A_FaceTarget();
			if (--rocketWindup == 0)
			{
				for (int i = -1; i <= 1; i++)
				{
					let r = SpawnMissileAngleZ(Pos.Z + Height * 0.8, "CxHeavyRocket", Angle + i * 11, 0);
					if (r) { r.Vel.Z = (target.Pos.Z + 28 - r.Pos.Z) / max(1.0, range / r.Speed); }
				}
				A_StartSound("cx/shotgun", CHAN_BODY, 0, 1.0, ATTN_NONE, 0.7);
			}
			return;
		}
		if (--rocketWait <= 0 && range > 220 && CheckSight(target))
		{
			rocketWait = ROCKET_EVERY;
			rocketWindup = ROCKET_WINDUP;
			A_StartSound("cx/reload", CHAN_VOICE, 0, 1.0, ATTN_NONE);
			return;
		}
		if (--chargeWait <= 0 && health < SpawnHealth() / 2 && range < CHARGE_RANGE && range > SLAM_REACH && CheckSight(target))
		{
			chargeWait = CHARGE_EVERY;
			chargeTics = CHARGE_TICS;
			A_StartSound("cx/hiss", CHAN_VOICE, 0, 1.0, ATTN_NONE, 1.4);
		}
	}

	States
	{
	Vent:
		CXGN B 4 A_JumpIf(ventTics <= 0, "See");
		Loop;
	}
}
