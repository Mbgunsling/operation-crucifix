// The launcher. Stand-in for the classic HMAW: one round in the tube, reloaded
// by hand. Fire is a flat shot, alternate fire lobs the round over cover.
class CxRocketRound : CxSpare
{
	Default { Inventory.MaxAmount 6; Inventory.PickupMessage ""; }
	States { Spawn: CXPK I -1; Stop; }
}

class CxRocket : Actor
{
	const BLAST_DAMAGE = 260;
	const BLAST_RADIUS = 224;

	Default
	{
		Radius 6;
		Height 8;
		Speed 36;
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
		CXEX A 0 A_AlertMonsters();
		CXEX A 0 { bNoGravity = true; A_Stop(); }
		CXEX A 0 A_SetScale(2.2);
		CXEX A 0 Radius_Quake(4, 12, 0, 12, 0);
		CXEX A 6 Bright A_Explode(BLAST_DAMAGE, BLAST_RADIUS);
		CXEX A 5 Bright A_SetRenderStyle(0.6, STYLE_Translucent);
		CXEX A 5 Bright A_SetRenderStyle(0.3, STYLE_Translucent);
		Stop;
	}
}

class CxRocketLob : CxRocket
{
	Default
	{
		Speed 24;
		-NOGRAVITY
		Gravity 0.45;
	}
}

class CxHMAW : CxWeapon
{
	Default
	{
		Tag "HMAW";
		Weapon.SlotNumber 5;
		Weapon.SelectionOrder 500;
		CxWeapon.MagSize 1;
		CxWeapon.SpareType "CxRocketRound";
		Inventory.PickupMessage "";
		Inventory.PickupSound "cx/pickup";
	}

	action void CxLaunch(class<Actor> round)
	{
		CxMissile(round);
		CxFeel(4.0);
		invoker.loaded--;
		A_StartSound("cx/shotgun", CHAN_WEAPON);
		A_StartSound("cx/hiss", CHAN_AUTO);
		A_AlertMonsters();
	}

	States
	{
	Spawn:
		CXPK J -1;
		Stop;
	Ready:
		CXMW A 1 A_WeaponReady(WRF_ALLOWRELOAD);
		Loop;
	Select:
		CXMW A 1 A_Raise(8);
		Loop;
	Deselect:
		CXMW A 1 A_Lower(8);
		Loop;
	Fire:
		CXMW A 0 CxNeedRound();
		CXMW B 3 Bright CxLaunch("CxRocket");
		CXMW E 4;
		CXMW F 5;
		CXMW A 8;
		Goto Ready;
	AltFire:
		CXMW A 0 CxNeedRound();
		CXMW B 3 Bright CxLaunch("CxRocketLob");
		CXMW E 4;
		CXMW F 5;
		CXMW A 8;
		Goto Ready;
	Melee:
		CXMW F 4 A_StartSound("cx/stab", CHAN_WEAPON);
		CXMW D 8 CxStrike(40, 64);
		CXMW F 4;
		CXMW A 10;
		Goto Ready;
	Empty:
		CXMW A 6 A_StartSound("cx/empty", CHAN_WEAPON);
		Goto Reload;
	Reload:
		CXMW A 0 CxCanReload();
		CXMW G 8 A_StartSound("cx/reload", CHAN_WEAPON);
		CXMW H 14;
		CXMW K 24;
		CXMW H 14;
		CXMW I 8;
		CXMW F 4;
		CXMW A 0 CxSwapMagazine();
		Goto Ready;
	}
}
