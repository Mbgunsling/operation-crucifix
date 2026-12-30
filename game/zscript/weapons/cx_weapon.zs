// Base for every weapon. Real magazines: the rounds in the weapon are counted in
// `loaded`; spare magazines (or loose shells) are an inventory item. Swapping a
// magazine throws away whatever was left in the old one.
class CxWeapon : Weapon
{
	const BULLET_RANGE = 8192;

	int loaded;
	int magSize;
	class<Inventory> spareType;

	property MagSize: magSize;
	property SpareType: spareType;

	// Feel: how hard the weapon kicks the view (degrees), and whether it throws a case.
	double kick;
	bool throwsCase;
	property Kick: kick;
	property ThrowsCase: throwsCase;

	Default
	{
		+WEAPON.AMMO_OPTIONAL
		+WEAPON.NOALERT
		CxWeapon.Kick 0.7;
		CxWeapon.ThrowsCase true;
	}

	// Everything the marine sees and feels when a weapon goes off, other than the round itself.
	action void CxFeel(double kick, bool smoke = true, bool throwCase = false, Color flash = 0xFFB060)
	{
		let p = CxPathfinder(self);
		if (p == null)
		{
			return;
		}
		p.CxRecoil(kick, flash);
		Vector3 fwd = (cos(Angle) * cos(Pitch), sin(Angle) * cos(Pitch), -sin(Pitch));
		Vector3 side = (cos(Angle - 90), sin(Angle - 90), 0);
		Vector3 eye = Pos + (0, 0, player.viewz - Pos.Z - 7);
		if (smoke)
		{
			for (int i = 0; i < 2; i++)
			{
				let s = Spawn("CxMuzzleSmoke", eye + fwd * 30, ALLOW_REPLACE);
				if (s) { s.vel = Vel + fwd * frandom(1.5, 3) + (frandom(-0.4, 0.4), frandom(-0.4, 0.4), frandom(0, 0.5)); }
			}
		}
		if (throwCase)
		{
			let c = Spawn("CxCasing", eye + fwd * 16 + side * 7, ALLOW_REPLACE);
			if (c) { c.vel = Vel + side * frandom(3, 5) + fwd * frandom(-0.5, 1) + (0, 0, frandom(2.5, 4.5)); }
		}
	}

	// How far the leaning eye is to the right of the body: shots start there.
	action double CxSide()
	{
		let p = CxPathfinder(self);
		return p ? p.leanSide : 0;
	}

	// A missile that leaves from the leaning eye, straight along the crosshair.
	action Actor CxMissile(class<Actor> type)
	{
		double side = CxSide();
		return SpawnPlayerMissile(type, 1e37, side * sin(Angle), -side * cos(Angle), noautoaim: true);
	}

	action void CxTrace(double ang, double pit)
	{
		FLineTraceData hit;
		double side = CxSide();
		LineTrace(ang, BULLET_RANGE, pit, 0, player.viewz - Pos.Z, 0, side, data: hit);
		if (hit.Distance < 160)
		{
			return;
		}
		Vector3 dir = (cos(ang) * cos(pit), sin(ang) * cos(pit), -sin(pit));
		let t = CxTracer(Spawn("CxTracer", Pos + (side * sin(Angle), -side * cos(Angle), player.viewz - Pos.Z - 8) + dir * 70, ALLOW_REPLACE));
		if (t)
		{
			t.vel = dir * CxTracer.SPEED;
			t.life = int((hit.Distance - 70) / CxTracer.SPEED);
		}
	}

	override void PostBeginPlay()
	{
		Super.PostBeginPlay();
		loaded = magSize;
	}

	action state CxNeedRound()
	{
		if (invoker.loaded > 0)
		{
			return null;
		}
		if (CountInv(invoker.spareType) > 0)		// dry with spares in hand: reload without being asked
		{
			return ResolveState("Reload");
		}
		return ResolveState("Empty");
	}

	action state CxCanReload()
	{
		if (invoker.loaded >= invoker.magSize || CountInv(invoker.spareType) < 1)
		{
			return ResolveState("Ready");
		}
		return null;
	}

	action void CxBullet(double spread, int pellets, int power, Sound snd, bool loud = true)
	{
		invoker.loaded--;
		A_StartSound(snd, CHAN_WEAPON);
		// Shots go exactly where the crosshair points: no aim assistance.
		for (int i = 0; i < pellets; i++)
		{
			double ang = Angle + frandom(-spread, spread);
			double pit = Pitch + frandom(-spread, spread) * 0.7;
			if (i < 3)
			{
				CxTrace(ang, pit);
			}
			LineAttack(ang, BULLET_RANGE, pit, power, 'Hitscan', "CxPuff", 0, null, 0, 0, CxSide());
		}
		CxFeel(invoker.kick, true, invoker.throwsCase);
		if (loud)
		{
			A_AlertMonsters();
		}
	}

	action void CxStrike(int damage, double reach)
	{
		A_CustomPunch(damage, true, CPF_NOTURN, "CxPuff", reach);
	}

	action void CxSwapMagazine()
	{
		A_TakeInventory(invoker.spareType, 1);
		invoker.loaded = invoker.magSize;
	}

	action void CxLoadOne()
	{
		A_TakeInventory(invoker.spareType, 1);
		invoker.loaded++;
	}
}

// Sidearm. Alternate fire fits or removes the suppressor.
class CxMSP : CxWeapon
{
	const SHOT_DAMAGE = 17;
	const DAMAGE_SUPPRESSED = 14;
	const SPREAD = 1.5;

	bool suppressed;

	Default
	{
		Tag "MSP";
		CxWeapon.Kick 0.9;
		Weapon.SlotNumber 1;
		Weapon.SelectionOrder 300;
		CxWeapon.MagSize 15;
		CxWeapon.SpareType "CxMagMSP";
		+WEAPON.NOAUTOFIRE
	}

	action void CxFireMSP()
	{
		if (invoker.suppressed)
		{
			CxBullet(SPREAD, 1, DAMAGE_SUPPRESSED, "cx/mspq", false);
		}
		else
		{
			CxBullet(SPREAD, 1, SHOT_DAMAGE, "cx/msp");
		}
	}

	action void CxToggleSuppressor()
	{
		invoker.suppressed = !invoker.suppressed;
		A_StartSound("cx/shell", CHAN_WEAPON);
		A_Log(invoker.suppressed ? "Suppressor fitted" : "Suppressor removed");
	}

	States
	{
	Spawn:
		TNT1 A -1;
		Stop;
	Ready:
		CXMS A 1 A_WeaponReady(WRF_ALLOWRELOAD);
		Loop;
	Select:
		CXMS A 1 A_Raise(12);
		Loop;
	Deselect:
		CXMS A 1 A_Lower(12);
		Loop;
	Fire:
		CXMS A 0 CxNeedRound();
		CXMS B 2 Bright CxFireMSP();
		CXMS E 2;
		CXMS F 2;
		CXMS A 2;
		Goto Ready;
	AltFire:
		CXMS C 14 CxToggleSuppressor();
		Goto Ready;
	Melee:
		CXMS C 4 A_StartSound("cx/stab", CHAN_WEAPON);
		CXMS D 6 CxStrike(40, 72);
		CXMS F 3;
		CXMS A 7;
		Goto Ready;
	Empty:
		CXMS A 10 A_StartSound("cx/empty", CHAN_WEAPON);
		Goto Ready;
	Reload:
		CXMS A 0 CxCanReload();
		CXMS G 5 A_StartSound("cx/reload", CHAN_WEAPON);
		CXMS H 5;
		CXMS K 8;
		CXMS H 5;
		CXMS I 5;
		CXMS F 4;
		CXMS A 0 CxSwapMagazine();
		Goto Ready;
	}
}

// Main rifle. Its melee is the BAK bayonet thrust.
class CxMBR : CxWeapon
{
	const SHOT_DAMAGE = 22;
	const SPREAD = 2.0;
	const BAYONET_DAMAGE = 70;
	const BAYONET_REACH = 88;

	Default
	{
		CxWeapon.Kick 0.75;
		Tag "MBR CLASSIC";
		Weapon.SlotNumber 2;
		Weapon.SelectionOrder 100;
		CxWeapon.MagSize 30;
		CxWeapon.SpareType "CxMagMBR";
	}

	States
	{
	Spawn:
		TNT1 A -1;
		Stop;
	Ready:
		CXMB A 1 A_WeaponReady(WRF_ALLOWRELOAD);
		Loop;
	Select:
		CXMB A 1 A_Raise(12);
		Loop;
	Deselect:
		CXMB A 1 A_Lower(12);
		Loop;
	Fire:
		CXMB A 0 CxNeedRound();
		CXMB B 2 Bright CxBullet(SPREAD, 1, SHOT_DAMAGE, "cx/mbr");
		CXMB E 1;
		CXMB F 1;
		CXMB A 0 A_ReFire();
		Goto Ready;
	AltFire:		// the design's alternate fire for the rifle: the bayonet thrust (also on the melee key)
		CXMB A 0;
		Goto Melee;
	Melee:
		CXMB F 3 A_StartSound("cx/stab", CHAN_WEAPON);
		CXMB D 7 CxStrike(BAYONET_DAMAGE, BAYONET_REACH);
		CXMB F 4;
		CXMB A 8;
		Goto Ready;
	Empty:
		CXMB A 10 A_StartSound("cx/empty", CHAN_WEAPON);
		Goto Ready;
	Reload:
		CXMB A 0 CxCanReload();
		CXMB G 6 A_StartSound("cx/reload", CHAN_WEAPON);
		CXMB H 10;
		CXMB K 14;
		CXMB H 10;
		CXMB I 6;
		CXMB F 4;
		CXMB A 0 CxSwapMagazine();
		Goto Ready;
	}
}

// Trench gun. Loads one shell at a time; alternate fire is slam fire.
class CxM1897 : CxWeapon
{
	const PELLETS = 9;
	const SHOT_DAMAGE = 7;
	const SPREAD = 5.0;
	const SLAM_SPREAD = 8.5;

	Default
	{
		CxWeapon.Kick 3.2;
		Tag "M1897";
		Weapon.SlotNumber 3;
		Weapon.SelectionOrder 200;
		CxWeapon.MagSize 5;
		CxWeapon.SpareType "CxShell12";
	}

	States
	{
	Spawn:
		TNT1 A -1;
		Stop;
	Ready:
		CXSG A 1 A_WeaponReady(WRF_ALLOWRELOAD);
		Loop;
	Select:
		CXSG A 1 A_Raise(12);
		Loop;
	Deselect:
		CXSG A 1 A_Lower(12);
		Loop;
	Fire:
		CXSG A 0 CxNeedRound();
		CXSG B 3 Bright CxBullet(SPREAD, PELLETS, SHOT_DAMAGE, "cx/shotgun");
		CXSG E 3;
		CXSG F 4;
		CXSG J 7 A_StartSound("cx/shell", CHAN_WEAPON);
		CXSG F 3;
		CXSG A 7;
		Goto Ready;
	AltFire:
		CXSG A 0 CxNeedRound();
		CXSG B 3 Bright CxBullet(SLAM_SPREAD, PELLETS, SHOT_DAMAGE, "cx/shotgun");
		CXSG E 2;
		CXSG J 5 A_StartSound("cx/shell", CHAN_WEAPON);
		CXSG F 3;
		Goto Ready;
	Melee:
		CXSG C 4 A_StartSound("cx/stab", CHAN_WEAPON);
		CXSG D 6 CxStrike(45, 72);
		CXSG F 3;
		CXSG A 9;
		Goto Ready;
	Empty:
		CXSG A 10 A_StartSound("cx/empty", CHAN_WEAPON);
		Goto Ready;
	Reload:
		CXSG A 0 CxCanReload();
	ReloadShell:
		CXSG G 5 A_StartSound("cx/shell", CHAN_WEAPON);
		CXSG K 6;
		CXSG G 3;
		CXSG C 0 CxLoadOne();
		CXSG C 0 A_JumpIf(invoker.loaded >= invoker.magSize || CountInv("CxShell12") < 1, "ReloadDone");
		CXSG C 0 A_JumpIf(player.cmd.buttons & (BT_ATTACK | BT_ALTATTACK), "ReloadDone");
		Goto ReloadShell;
	ReloadDone:
		CXSG I 4;
		CXSG F 3;
		Goto Ready;
	}
}

// Machine gun. Alternate fire braces it: slow movement, much tighter fire.
class CxMG : CxWeapon
{
	const SHOT_DAMAGE = 24;
	const SPREAD = 5.0;
	const BRACED_SPREAD = 1.5;

	bool braced;

	Default
	{
		CxWeapon.Kick 0.6;
		Tag "AN-MG";
		Weapon.SlotNumber 4;
		Weapon.SelectionOrder 400;
		CxWeapon.MagSize 100;
		CxWeapon.SpareType "CxDrumMG";
		Inventory.PickupMessage "";
		Inventory.PickupSound "cx/pickup";
	}

	action void CxToggleBrace()
	{
		invoker.braced = !invoker.braced;
		A_StartSound("cx/shell", CHAN_WEAPON);
		A_Log(invoker.braced ? "Braced" : "Brace released");
	}

	States
	{
	Spawn:
		CXPK F -1;
		Stop;
	Ready:
		CXMG A 1 A_WeaponReady(WRF_ALLOWRELOAD);
		Loop;
	Select:
		CXMG A 1 A_Raise(8);
		Loop;
	Deselect:
		CXMG A 1 A_Lower(8);
		Loop;
	Fire:
		CXMG A 0 CxNeedRound();
		CXMG B 1 Bright CxBullet(invoker.braced ? BRACED_SPREAD : SPREAD, 1, SHOT_DAMAGE, "cx/mg");
		CXMG E 1;
		CXMG F 1;
		CXMG A 0 A_ReFire();
		Goto Ready;
	AltFire:
		CXMG C 14 CxToggleBrace();
	AltRelease:
		CXMG A 1 A_JumpIf(!(player.cmd.buttons & BT_ALTATTACK), "Ready");
		Loop;
	Melee:
		CXMG C 6 A_StartSound("cx/stab", CHAN_WEAPON);
		CXMG D 8 CxStrike(45, 72);
		CXMG F 3;
		CXMG A 13;
		Goto Ready;
	Empty:
		CXMG A 10 A_StartSound("cx/empty", CHAN_WEAPON);
		Goto Ready;
	Reload:
		CXMG A 0 CxCanReload();
		CXMG G 8 A_StartSound("cx/reload", CHAN_WEAPON);
		CXMG H 25;
		CXMG K 40;
		CXMG H 25;
		CXMG I 8;
		CXMG F 4;
		CXMG A 0 CxSwapMagazine();
		Goto Ready;
	}
}
