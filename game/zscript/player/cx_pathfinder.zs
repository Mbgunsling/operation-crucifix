class CxPathfinder : PlayerPawn
{
	// Set by the mission script, drawn by the heads-up display.
	String objective;
	String radioLine;
	int radioTics;
	String banner;
	bool inBrief;		// the briefing screen is up
	String briefPic;
	int timerTics;		// a countdown the mission shows on the HUD; 0 = none
	int deadTics;
	int briefTics;		// no firing for a moment after it closes

	override void FireWeapon(State stat)
	{
		if (inBrief || briefTics > 0)
		{
			return;
		}
		Super.FireWeapon(stat);
	}

	// Squadmates' rounds never hurt the marine.
	override int DamageMobj(Actor inflictor, Actor source, int damage, Name mod, int flags, double angle)
	{
		if (source is "CxMarine")
		{
			return 0;
		}
		return Super.DamageMobj(inflictor, source, damage, mod, flags, angle);
	}

	const SPRINT_FACTOR = 1.8;
	const AIR_JUMPS = 1;
	const AIR_JUMP_SPEED = 11.0;
	const DASH_SPEED = 28.0;
	const DASH_COOLDOWN = 40;

	int prevButtons;
	int airJumpsLeft;
	int dashCooldown;
	const DASH_TAP_TICS = 10;
	int dashTapLeft;

	const SLIDE_TICS = 24;
	const SLIDE_SPEED = 16.0;
	const SLIDE_MIN_SPEED = 10.0;
	const SLIDE_DECAY = 0.96;
	const CLIMB_REACH = 64.0;
	const CLIMB_COOLDOWN = 12;

	int slideTics;
	Vector2 slideDir;
	double slideSpeed;
	int climbCooldown;

	const LEAN_DISTANCE = 30.0;
	const LEAN_ROLL = 14.0;
	const LEAN_STEP = 0.2;
	const LEAN_WALL_GAP = 8.0;

	double leanNow;
	double leanReach;
	double leanSide;		// how far the eye is to the right of the body, for aiming
	int groundTics;

	// Firing feel. The view kicks up, recovers most of the way, rolls a touch and punches out.
	const RECOIL_RETURN = 0.65;
	double recoilDebt;
	double kickRoll;
	double fovPunch;
	int flashTics;

	void CxRecoil(double kick, Color flash)
	{
		A_SetPitch(Pitch - kick, SPF_INTERPOLATE);
		A_SetAngle(Angle + frandom(-0.3, 0.3) * kick, SPF_INTERPOLATE);
		recoilDebt += kick * RECOIL_RETURN;
		kickRoll = frandom(0.4, 0.8) * kick * (random(0, 1) ? 1 : -1);
		fovPunch = min(0.05, 0.012 + kick * 0.008);
		A_AttachLight('cxflash', DynamicLight.PointLight, flash, int(110 + kick * 25), 0,
			DynamicLight.LF_ATTENUATE | DynamicLight.LF_DONTLIGHTSELF, (0, 0, player.viewheight));
		flashTics = 2;
		if (kick >= 2)
		{
			A_QuakeEx(kick * 0.4, kick * 0.4, kick * 0.4, 7, 0, 48, "", QF_SCALEDOWN);
		}
	}

	// A weapon that has just run dry reloads by itself as soon as it comes back to rest.
	void CxAutoReload()
	{
		let w = CxWeapon(player.ReadyWeapon);
		let psp = player.GetPSprite(PSP_WEAPON);
		if (w == null || psp == null || w.loaded > 0 || CountInv(w.spareType) < 1)
		{
			return;
		}
		State reload = w.FindState("Reload");
		if (reload && w.InStateSequence(psp.CurState, w.FindState("Ready")))
		{
			player.SetPSprite(PSP_WEAPON, reload);
		}
	}

	// Picking up shotgun shells of either kind tops the wrist shotgun up at once.
	int shellsSeen;
	void CxWristRefill()
	{
		int shells = CountInv("CxShell12") + CountInv("CxShell410");
		if (shells > shellsSeen && wristLoaded < WRIST_SHELLS)
		{
			wristLoaded = WRIST_SHELLS;
			if (wristReloading)
			{
				wristReloading = false;
				wristBusy = 0;
			}
			A_StartSound("cx/shell", CHAN_5);
		}
		shellsSeen = shells;
	}

	void CxFeelTick()
	{
		if (recoilDebt > 0.01)
		{
			double step = recoilDebt * 0.28;
			A_SetPitch(Pitch + step, SPF_INTERPOLATE);
			recoilDebt -= step;
		}
		kickRoll *= 0.55;
		if (flashTics > 0 && --flashTics == 0)
		{
			A_RemoveLight('cxflash');
		}
		let w = CxWeapon(player.ReadyWeapon);
		if (w && !(w is "CxAMR") && (fovPunch > 0 || w.FOVScale != 1))
		{
			fovPunch = fovPunch < 0.002 ? 0 : fovPunch * 0.6;
			w.FOVScale = 1 - fovPunch;
		}
	}

	const WALLRUN_TICS = 70;
	const WALLRUN_SPEED = 15.0;
	const WALLRUN_MIN_SPEED = 7.0;
	const WALLRUN_SINK = 0.25;
	const WALLRUN_ROLL = 10.0;
	const WALLRUN_ROLL_STEP = 2.0;
	const WALL_REACH = 12.0;
	const WALLCLIMB_TICS = 22;
	const WALLCLIMB_SPEED = 7.0;
	const WALLJUMP_PUSH = 9.0;
	const WALLJUMP_UP = 9.0;
	const WALLJUMP_COOLDOWN = 8;

	int wallRunLeft;
	int wallClimbLeft;
	int wallCooldown;
	double wallRoll;
	Vector2 wallNormal;

	const GRAPPLE_RANGE = 1100.0;
	const GRAPPLE_PULL = 1.8;
	const GRAPPLE_MAX_SPEED = 26.0;
	const GRAPPLE_TICS = 105;
	const GRAPPLE_COOLDOWN = 70;
	const GRAPPLE_RELEASE = 56.0;
	const GRAPPLE_ROPE_STEP = 24.0;

	bool grappling;
	Vector3 grappleAt;
	int grappleLeft;
	int grappleCooldown;

	const GRENADE_TYPES = 8;
	const THROW_COOLDOWN = 35;
	const WRIST_SHELLS = 3;
	const WRIST_PELLETS = 6;
	const WRIST_DAMAGE = 8;
	const WRIST_SHOT_TICS = 12;
	const WRIST_RELOAD_TICS = 70;
	const BRACED_SPEED = 0.5;

	int grenadeType;
	int throwCooldown;
	int wristLoaded;
	int wristBusy;
	bool wristReloading;

	Default
	{
		Speed 1;
		Health 100;
		Radius 16;
		Height 56;
		Player.AttackZOffset 13;	// shots leave from the eye (view height 41), so they land on the crosshair
		MaxStepHeight 32;     // over logs, roots and the lips of sloped ground
		Mass 100;
		PainChance 255;
		Player.DisplayName "Pathfinder";
		Player.JumpZ 8;
		Player.StartItem "CxVest";
		Player.StartItem "CxMBR";
		Player.StartItem "CxMSP";
		Player.StartItem "CxM1897";
		Player.StartItem "CxMagMBR", 4;
		Player.StartItem "CxMagMSP", 3;
		Player.StartItem "CxShell12", 15;
		Player.StartItem "CxShell410", 6;
		Player.StartItem "CxGrenFrag", 2;
		Player.StartItem "CxGrenFlash", 1;
		Player.StartItem "CxGrenSmoke", 1;
	}

	States
	{
	Spawn:
		TNT1 A -1;
		Loop;
	See:
		TNT1 A 4;
		Loop;
	Pain:
		TNT1 A 4;
		Goto Spawn;
	Death:
		TNT1 A -1;
		Stop;
	}

	// Dead: fire, jump or the use key returns the marine to the last checkpoint.
	override void DeathThink()
	{
		deadTics++;
		if (deadTics > 35 && (player.cmd.buttons & (BT_ATTACK | BT_JUMP | BT_USER2 | BT_RELOAD)))
		{
			player.cmd.buttons |= BT_USE;
		}
		Super.DeathThink();
	}

	override void PostBeginPlay()
	{
		Super.PostBeginPlay();
		wristLoaded = WRIST_SHELLS;
	}

	override void PlayerThink()
	{
		if (level.maptime % 5 == 0)
		{
			let thing = CxUsable();
			canUse = health > 0 && thing != null && !(thing is "CxConsole" && CxConsole(thing).wasUsed);
		}
		// Sprint: held key, set before the engine moves the player this tic.
		if (player != null && player.mo == self)
		{
			let mg = CxMG(player.ReadyWeapon);
			if (mg != null && mg.braced)
			{
				Speed = BRACED_SPEED;
			}
			else
			{
				Speed = (player.cmd.buttons & BT_USER1) ? SPRINT_FACTOR : 1.0;
			}
		}
		if (briefTics > 0)
		{
			briefTics--;
		}
		Super.PlayerThink();
		if (player == null || player.mo != self || health <= 0)
		{
			return;
		}
		int buttons = player.cmd.buttons;
		int pressed = buttons & ~prevButtons;
		prevButtons = buttons;

		bool onWall = CxWallRun(buttons, pressed);
		CxGrappleTick(pressed);
		if (!onWall && !CxClimb(buttons))
		{
			CxAirJump(pressed);
		}
		CxDash(pressed);
		CxSlide(buttons, pressed);
		CxLean(buttons);
		CxFeelTick();
		CxAutoReload();
		CxWristRefill();
		CxGearTimers();
	}

	// One extra jump in the air. It comes back on landing.
	void CxAirJump(int pressed)
	{
		if (player.onground || waterlevel >= 2)
		{
			airJumpsLeft = AIR_JUMPS;
			return;
		}
		if ((pressed & BT_JUMP) && airJumpsLeft > 0)
		{
			Vel.Z = AIR_JUMP_SPEED;
			airJumpsLeft--;
			A_StartSound("cx/boost", CHAN_BODY);
		}
	}

	// A short burst in the direction of movement, or forward when standing still.
	void CxDash(int pressed)
	{
		// Two presses of the sprint key within DASH_TAP_TICS make a dash.
		bool doubleTap = false;
		if (dashTapLeft > 0)
		{
			dashTapLeft--;
		}
		if (pressed & BT_USER1)
		{
			doubleTap = dashTapLeft > 0;
			dashTapLeft = doubleTap ? 0 : DASH_TAP_TICS;
		}
		if (dashCooldown > 0)
		{
			dashCooldown--;
			return;
		}
		if (!doubleTap)
		{
			return;
		}
		Vector2 dir = AngleToVector(Angle, player.cmd.forwardmove)
			+ AngleToVector(Angle - 90, player.cmd.sidemove);
		if (dir.Length() < 1)
		{
			dir = AngleToVector(Angle);
		}
		else
		{
			dir = dir.Unit();
		}
		Vel.X = dir.X * DASH_SPEED;
		Vel.Y = dir.Y * DASH_SPEED;
		if (Vel.Z < 0)
		{
			Vel.Z = 0;
		}
		dashCooldown = DASH_COOLDOWN;
		A_StartSound("cx/dash", CHAN_BODY);
	}

	// Holding jump in the air while facing a ledge within reach lifts the player onto it.
	bool CxClimb(int buttons)
	{
		if (climbCooldown > 0)
		{
			climbCooldown--;
			return false;
		}
		if (player.onground || !(buttons & BT_JUMP) || Vel.Z > 4)
		{
			return false;
		}
		double ahead = Radius + 12;
		double ledge = GetZAt(ahead, 0);
		double roof = GetZAt(ahead, 0, 0, GZF_CEILING);
		double rise = ledge - Pos.Z;
		if (rise <= MaxStepHeight || rise > CLIMB_REACH || roof - ledge < Height)
		{
			return false;
		}
		Vel.Z = sqrt(2.0 * rise) + 2.0;
		Vector2 push = AngleToVector(Angle, 2.0);
		Vel.X += push.X;
		Vel.Y += push.Y;
		climbCooldown = CLIMB_COOLDOWN;
		return true;
	}

	// Pressing crouch at a run starts a slide that keeps its speed for a moment.
	void CxSlide(int buttons, int pressed)
	{
		if (slideTics > 0)
		{
			if (!(buttons & BT_CROUCH) || !player.onground)
			{
				slideTics = 0;
				return;
			}
			Vel.X = slideDir.X * slideSpeed;
			Vel.Y = slideDir.Y * slideSpeed;
			slideSpeed *= SLIDE_DECAY;
			slideTics--;
			return;
		}
		if ((pressed & BT_CROUCH) && player.onground)
		{
			Vector2 v = (Vel.X, Vel.Y);
			if (v.Length() >= SLIDE_MIN_SPEED)
			{
				slideDir = v.Unit();
				slideSpeed = SLIDE_SPEED;
				slideTics = SLIDE_TICS;
			}
		}
	}

	// leanNow runs from -1 (full left) to +1 (full right) and eases toward the held key.
	void CxLean(int buttons)
	{
		// Walking over slopes and steps drops "on ground" for a tick at a time; the lean must not follow that.
		groundTics = player.onground ? 6 : groundTics - 1;
		double target = 0;
		if (groundTics > 0)
		{
			if (buttons & BT_USER2) { target -= 1; }
			if (buttons & BT_USER3) { target += 1; }
		}
		leanNow += clamp(target - leanNow, -LEAN_STEP, LEAN_STEP);

		double reach = abs(leanNow) * LEAN_DISTANCE;
		if (reach > 0.1)
		{
			// Stop the view short of a wall so it never shows the far side.
			FLineTraceData hit;
			double toSide = leanNow > 0 ? Angle - 90 : Angle + 90;
			LineTrace(toSide, LEAN_DISTANCE + LEAN_WALL_GAP, 0, TRF_THRUACTORS,
				player.viewheight, data: hit);
			reach = min(reach, max(0, hit.Distance - LEAN_WALL_GAP));
		}
		leanReach += clamp(reach - leanReach, -3.0, 3.0);		// a wall coming and going eases, never snaps
		double offset = leanNow >= 0 ? leanReach : -leanReach;
		leanSide = offset;
		SetViewPos((0, -offset, 0));	// our own trace above keeps it out of walls
		A_SetViewRoll(leanNow * LEAN_ROLL + wallRoll + kickRoll, SPF_INTERPOLATE);
	}

	// ---- Wall running ---------------------------------------------------
	// In the air and pushing forward: beside a wall the marine runs along it,
	// facing a wall he runs a short way up it. Jump kicks off the wall.

	// Looks for a wall in the given direction. Its normal, pointing at the
	// marine, is left in wallNormal.
	bool CxFindWall(double toward)
	{
		FLineTraceData hit;
		LineTrace(toward, Radius + WALL_REACH, 0, TRF_THRUACTORS, Height * 0.5, data: hit);
		if (hit.HitType != TRACE_HitWall || hit.HitLine == null)
		{
			return false;
		}
		Vector2 along = hit.HitLine.delta.Unit();
		wallNormal = (-along.Y, along.X);
		if (wallNormal dot (Pos.XY - hit.HitLocation.XY) < 0)
		{
			wallNormal = -wallNormal;
		}
		return true;
	}

	void CxEaseWallRoll(double target)
	{
		wallRoll += clamp(target - wallRoll, -WALLRUN_ROLL_STEP, WALLRUN_ROLL_STEP);
	}

	void CxWallJump()
	{
		Vel.XY += wallNormal * WALLJUMP_PUSH;
		Vel.Z = WALLJUMP_UP;
		wallCooldown = WALLJUMP_COOLDOWN;
		wallRunLeft = WALLRUN_TICS;
		airJumpsLeft = AIR_JUMPS;
		A_StartSound("cx/boost", CHAN_BODY);
	}

	// Returns true while the marine is on a wall.
	bool CxWallRun(int buttons, int pressed)
	{
		if (wallCooldown > 0)
		{
			wallCooldown--;
		}
		if (player.onground || waterlevel >= 2)
		{
			wallRunLeft = WALLRUN_TICS;
			wallClimbLeft = WALLCLIMB_TICS;
			CxEaseWallRoll(0);
			return false;
		}
		if (player.cmd.forwardmove <= 0 || wallCooldown > 0 || grappling)
		{
			CxEaseWallRoll(0);
			return false;
		}
		Vector2 facing = AngleToVector(Angle);

		// Up the wall.
		if (wallClimbLeft > 0 && CxFindWall(Angle) && (facing dot wallNormal) < -0.8)
		{
			CxEaseWallRoll(0);
			if (pressed & BT_JUMP)
			{
				CxWallJump();
				return true;
			}
			wallClimbLeft--;
			Vel.XY *= 0.5;
			Vel.Z = WALLCLIMB_SPEED;
			return true;
		}

		// Along the wall.
		if (wallRunLeft <= 0 || Vel.XY.Length() < WALLRUN_MIN_SPEED)
		{
			CxEaseWallRoll(0);
			return false;
		}
		double side = 0;
		if (CxFindWall(Angle + 90))
		{
			side = 1;
		}
		else if (CxFindWall(Angle - 90))
		{
			side = -1;
		}
		if (side == 0)
		{
			CxEaseWallRoll(0);
			return false;
		}
		Vector2 along = (-wallNormal.Y, wallNormal.X);
		if ((along dot facing) < 0)
		{
			along = -along;
		}
		if ((along dot facing) < 0.3)
		{
			CxEaseWallRoll(0);
			return false;
		}
		CxEaseWallRoll(side * WALLRUN_ROLL);
		if (pressed & BT_JUMP)
		{
			CxWallJump();
			return true;
		}
		wallRunLeft--;
		Vel.XY = along * WALLRUN_SPEED - wallNormal * 0.5;
		// Cancel this tic's gravity, leaving a slow sink.
		Vel.Z = max(Vel.Z * 0.85, 0) + GetGravity() - WALLRUN_SINK;
		return true;
	}

	// ---- Grappling hook --------------------------------------------------
	// Fires at whatever the marine is looking at and pulls him toward it. He
	// keeps his momentum, so letting go early (the key again, or jump) flings
	// him on.

	void CxGrapple()
	{
		if (grappling)
		{
			CxReleaseGrapple();
			return;
		}
		if (grappleCooldown > 0)
		{
			A_StartSound("cx/empty", CHAN_7);
			return;
		}
		FLineTraceData hit;
		LineTrace(Angle, GRAPPLE_RANGE, Pitch, TRF_THRUACTORS, player.viewz - Pos.Z, data: hit);
		A_StartSound("cx/throw", CHAN_7);
		if (hit.HitType == TRACE_HitNone)
		{
			grappleCooldown = 20;
			return;
		}
		grappleAt = hit.HitLocation;
		grappleLeft = GRAPPLE_TICS;
		grappling = true;
	}

	void CxReleaseGrapple()
	{
		grappling = false;
		grappleCooldown = GRAPPLE_COOLDOWN;
		A_StartSound("cx/shell", CHAN_7);
	}

	void CxGrappleTick(int pressed)
	{
		if (grappleCooldown > 0)
		{
			grappleCooldown--;
		}
		if (!grappling)
		{
			return;
		}
		Vector3 from = Pos + (0, 0, Height * 0.6);
		Vector3 rope = grappleAt - from;
		double length = rope.Length();
		grappleLeft--;
		if (length < GRAPPLE_RELEASE || grappleLeft <= 0 || (pressed & BT_JUMP))
		{
			CxReleaseGrapple();
			return;
		}
		Vector3 pull = rope / length;
		Vel += pull * GRAPPLE_PULL;
		Vel.Z += GetGravity() * 0.8;
		if (Vel.Length() > GRAPPLE_MAX_SPEED)
		{
			Vel = Vel.Unit() * GRAPPLE_MAX_SPEED;
		}
		for (double d = GRAPPLE_ROPE_STEP; d < length; d += GRAPPLE_ROPE_STEP)
		{
			Spawn("CxRopeBit", from + pull * d - (0, 0, 10));
		}
		Spawn("CxRopeBit", grappleAt);
	}

	// ---- Grenades -------------------------------------------------------

	clearscope String CxGrenadeName(int type)
	{
		static const String names[] = { "HE FRAG", "CONC / EMP", "FLASH", "IR SMOKE", "FLARE", "CHAFF", "FOAM", "PLASMA" };
		return names[type];
	}

	clearscope class<Inventory> CxGrenadeItem(int type)
	{
		static const String items[] = { "CxGrenFrag", "CxGrenConc", "CxGrenFlash", "CxGrenSmoke", "CxGrenFlare",
			"CxGrenChaff", "CxGrenFoam", "CxGrenPlasma" };
		return (class<Inventory>)(items[type]);
	}

	class<Actor> CxGrenadeShot(int type)
	{
		static const String shots[] = { "CxShotFrag", "CxShotConc", "CxShotFlash", "CxShotSmoke", "CxShotFlare",
			"CxShotChaff", "CxShotFoam", "CxShotPlasma" };
		return (class<Actor>)(shots[type]);
	}

	clearscope int CxGrenadeCount()
	{
		return CountInv(CxGrenadeItem(grenadeType));
	}

	// Moves to the next payload the marine is actually carrying.
	void CxNextGrenade()
	{
		for (int i = 1; i <= GRENADE_TYPES; i++)
		{
			int type = (grenadeType + i) % GRENADE_TYPES;
			if (CountInv(CxGrenadeItem(type)) > 0)
			{
				grenadeType = type;
				break;
			}
		}
		A_StartSound("cx/shell", CHAN_6);
	}

	void CxThrowGrenade()
	{
		if (throwCooldown > 0)
		{
			return;
		}
		if (CxGrenadeCount() < 1)
		{
			A_StartSound("cx/empty", CHAN_6);
			return;
		}
		let thrown = SpawnPlayerMissile(CxGrenadeShot(grenadeType), 1e37, leanSide * sin(Angle), -leanSide * cos(Angle));
		if (thrown != null)
		{
			thrown.Vel.Z += 4;
		}
		A_TakeInventory(CxGrenadeItem(grenadeType), 1);
		A_StartSound("cx/throw", CHAN_6);
		throwCooldown = THROW_COOLDOWN;
	}

	// ---- Melee -----------------------------------------------------------
	// One key for every weapon: the rifle thrusts its bayonet, the others strike.

	void CxMelee()
	{
		let w = player.ReadyWeapon;
		if (w == null || !(player.WeaponState & WF_WEAPONREADY))
		{
			return;
		}
		let strike = w.FindState("Melee");
		if (strike != null)
		{
			player.SetPSprite(PSP_WEAPON, strike);
		}
	}

	// ---- Trishot wrist shotgun -------------------------------------------
	// Fires on its own key whatever the hands are doing, one shell a pull.
	// Pulling it empty starts its reload.

	// The wrist key doubles as the use key: facing a switch, door or anything
	// else that can be used, it uses that and does not fire.
	const USE_REACH = 48.0;		// gap between the marine and the thing
	bool canUse;				// something usable is in reach: the display shows the key

	bool CxTryUse()
	{
		FLineTraceData seen;
		LineTrace(Angle, USE_REACH, Pitch, 0, player.viewz - Pos.Z, data: seen);
		if (seen.HitType == TRACE_HitWall && seen.HitLine != null && seen.HitLine.special != 0
			&& (seen.HitLine.activation & SPAC_Use))
		{
			seen.HitLine.Activate(self, seen.LineSide, SPAC_Use);
			return true;
		}
		let thing = CxUsable();
		return thing != null && thing.Used(self);
	}

	// The nearest console or switch in front of the marine and within reach.
	// (A line trace passes through them: they are not shootable.)
	Actor CxUsable()
	{
		Actor best = null;
		double bestGap = USE_REACH;
		let near = BlockThingsIterator.Create(self, USE_REACH + 64);
		while (near.Next())
		{
			let a = near.thing;
			if (!(a is "CxConsole" || a is "CxTestSwitch"))
			{
				continue;
			}
			double gap = Distance2D(a) - a.Radius - Radius;
			if (gap < bestGap && abs(DeltaAngle(Angle, AngleTo(a))) < 50
				&& a.Pos.Z < Pos.Z + Height && a.Pos.Z + a.Height > Pos.Z && CheckSight(a))
			{
				best = a;
				bestGap = gap;
			}
		}
		return best;
	}

	void CxFireWrist()
	{
		if (CxTryUse())
		{
			return;
		}
		if (wristBusy > 0)
		{
			return;
		}
		if (wristLoaded < 1)
		{
			if (CountInv("CxShell410") < 1)
			{
				A_StartSound("cx/empty", CHAN_5);
				wristBusy = WRIST_SHOT_TICS;
				return;
			}
			wristReloading = true;
			wristBusy = WRIST_RELOAD_TICS;
			A_StartSound("cx/reload", CHAN_5);
			return;
		}
		wristLoaded--;
		wristBusy = WRIST_SHOT_TICS;
		A_StartSound("cx/wrist", CHAN_5);
		for (int i = 0; i < WRIST_PELLETS; i++)
		{
			LineAttack(Angle + frandom(-4, 4), 2048, Pitch + frandom(-3, 3), WRIST_DAMAGE,
				'Hitscan', "CxPuff", 0, null, 0, 0, leanSide);
		}
		A_AlertMonsters();
	}

	void CxGearTimers()
	{
		if (throwCooldown > 0)
		{
			throwCooldown--;
		}
		if (wristBusy > 0)
		{
			wristBusy--;
			if (wristBusy == 0 && wristReloading)
			{
				wristReloading = false;
				int shells = min(WRIST_SHELLS, CountInv("CxShell410"));
				A_TakeInventory("CxShell410", shells);
				wristLoaded = shells;
			}
		}
	}
}
