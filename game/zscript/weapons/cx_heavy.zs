// Three more weapons from the armory: the MGL (six 28 mm grenades in a cylinder),
// the Type 2 anti-materiel rifle and the PPC.

class CxRound28 : CxSpare
{
	Default { Inventory.MaxAmount 18; Inventory.PickupMessage ""; }
	States { Spawn: CXPK L -1; Stop; }
}

class CxMagAMR : CxSpare
{
	Default { Inventory.MaxAmount 4; Inventory.PickupMessage ""; }
	States { Spawn: CXPK N -1; Stop; }
}

class CxCellPPC : CxSpare
{
	Default { Inventory.MaxAmount 4; Inventory.PickupMessage ""; }
	States { Spawn: CXPK P -1; Stop; }
}

// 28 mm high explosive: bursts on whatever it hits.
class CxRound28Shot : CxRocket
{
	Default
	{
		Speed 30;
		-NOGRAVITY
		Gravity 0.35;
	}

	States
	{
	Death:
		CXEX A 0 A_StartSound("cx/boom", CHAN_BODY);
		CXEX A 0 A_AlertMonsters();
		CXEX A 0 { bNoGravity = true; A_Stop(); }
		CXEX A 0 A_SetScale(1.5);
		CXEX A 6 Bright A_Explode(130, 160);
		CXEX A 5 Bright A_SetRenderStyle(0.6, STYLE_Translucent);
		CXEX A 4 Bright A_SetRenderStyle(0.3, STYLE_Translucent);
		Stop;
	}
}

// The same round fired flat and fast, for a target in plain view.
class CxRound28Flat : CxRound28Shot
{
	Default
	{
		Speed 46;
		Gravity 0.12;
	}
}

class CxMGL : CxWeapon
{
	Default
	{
		Tag "MGL";
		Weapon.SlotNumber 6;
		Weapon.SelectionOrder 600;
		CxWeapon.MagSize 6;
		CxWeapon.SpareType "CxRound28";
		Inventory.PickupMessage "";
		Inventory.PickupSound "cx/pickup";
	}

	action void CxThump(class<Actor> round)
	{
		CxMissile(round);
		CxFeel(2.2);
		invoker.loaded--;
		A_StartSound("cx/shotgun", CHAN_WEAPON);
		A_AlertMonsters();
	}

	States
	{
	Spawn:
		CXPK K -1;
		Stop;
	Ready:
		CXGL A 1 A_WeaponReady(WRF_ALLOWRELOAD);
		Loop;
	Select:
		CXGL A 1 A_Raise(10);
		Loop;
	Deselect:
		CXGL A 1 A_Lower(10);
		Loop;
	Fire:
		CXGL A 0 CxNeedRound();
		CXGL B 3 Bright CxThump("CxRound28Shot");
		CXGL E 4;
		CXGL F 5;
		CXGL A 6;
		Goto Ready;
	AltFire:
		CXGL A 0 CxNeedRound();
		CXGL B 3 Bright CxThump("CxRound28Flat");
		CXGL E 4;
		CXGL F 5;
		CXGL A 6;
		Goto Ready;
	Melee:
		CXGL F 4 A_StartSound("cx/stab", CHAN_WEAPON);
		CXGL D 8 CxStrike(40, 64);
		CXGL F 4;
		CXGL A 10;
		Goto Ready;
	Empty:
		CXGL A 10 A_StartSound("cx/empty", CHAN_WEAPON);
		Goto Ready;
	Reload:
		CXGL A 0 CxCanReload();
		CXGL G 8 A_StartSound("cx/reload", CHAN_WEAPON);
	ReloadRound:
		CXGL H 6 A_StartSound("cx/shell", CHAN_WEAPON);
		CXGL K 6;
		CXGL H 0 CxLoadOne();
		CXGL H 0 A_JumpIf(invoker.loaded >= invoker.magSize || CountInv("CxRound28") < 1, "ReloadDone");
		CXGL H 0 A_JumpIf(player.cmd.buttons & (BT_ATTACK | BT_ALTATTACK), "ReloadDone");
		Goto ReloadRound;
	ReloadDone:
		CXGL I 6;
		CXGL F 4;
		Goto Ready;
	}
}

// Type 2 AMR: one very heavy round at a time. Alternate fire looks through the sight.
class CxAMR : CxWeapon
{
	const SHOT_DAMAGE = 220;
	bool scoped;

	Default
	{
		CxWeapon.Kick 4.5;
		Tag "TYPE 2 AMR";
		Weapon.SlotNumber 7;
		Weapon.SelectionOrder 700;
		CxWeapon.MagSize 5;
		CxWeapon.SpareType "CxMagAMR";
		Inventory.PickupMessage "";
		Inventory.PickupSound "cx/pickup";
	}

	action void CxScope(bool on)
	{
		invoker.scoped = on;
		A_ZoomFactor(on ? 4.0 : 1.0);
		// Through the scope the rifle itself is out of view; the HUD draws the sight picture.
		A_OverlayFlags(PSP_WEAPON, PSPF_ALPHA | PSPF_FORCEALPHA, on);
		A_OverlayAlpha(PSP_WEAPON, on ? 0.0 : 1.0);
	}

	States
	{
	Spawn:
		CXPK M -1;
		Stop;
	Ready:
		CXAM A 1 A_WeaponReady(WRF_ALLOWRELOAD);
		Loop;
	Select:
		CXAM A 1 A_Raise(8);
		Loop;
	Deselect:
		CXAM A 0 CxScope(false);
		CXAM A 1 A_Lower(8);
		Wait;
	Fire:
		CXAM A 0 CxNeedRound();
		CXAM B 3 Bright CxBullet(invoker.scoped ? 0.1 : 1.6, 1, SHOT_DAMAGE, "cx/shotgun");
		CXAM E 6;
		CXAM F 8;
		CXAM A 14;
		Goto Ready;
	AltFire:
		CXAM A 8 CxScope(!invoker.scoped);
		Goto Ready;
	Melee:
		CXAM F 4 A_StartSound("cx/stab", CHAN_WEAPON);
		CXAM D 8 CxStrike(45, 68);
		CXAM F 4;
		CXAM A 10;
		Goto Ready;
	Empty:
		CXAM A 10 A_StartSound("cx/empty", CHAN_WEAPON);
		Goto Ready;
	Reload:
		CXAM A 0 CxCanReload();
		CXAM A 0 CxScope(false);
		CXAM G 8 A_StartSound("cx/reload", CHAN_WEAPON);
		CXAM H 12;
		CXAM K 18;
		CXAM H 12;
		CXAM I 8;
		CXAM F 4;
		CXAM A 0 CxSwapMagazine();
		Goto Ready;
	}
}

// The PPC's bolt: fast, bright, with a small burst where it lands.
class CxPPCBolt : Actor
{
	Default
	{
		Radius 5;
		Height 6;
		Speed 64;
		Damage 0;
		Projectile;
		RenderStyle "Add";
		Scale 0.5;
	}

	States
	{
	Spawn:
		CXPB A 1 Bright;
		Loop;
	Death:
		CXPB A 0 A_StartSound("cx/hiss", CHAN_BODY);
		CXPB A 3 Bright A_Explode(55, 72);
		CXPB A 3 Bright A_SetScale(0.8);
		Stop;
	}
}

class CxPPCCharged : CxPPCBolt
{
	Default
	{
		Speed 44;
		Scale 1.1;
	}

	States
	{
	Death:
		CXPB A 0 A_StartSound("cx/boom", CHAN_BODY);
		CXPB A 0 A_AlertMonsters();
		CXPB A 4 Bright A_Explode(240, 200);
		CXPB A 4 Bright A_SetScale(2.0);
		Stop;
	}
}

class CxPPC : CxWeapon
{
	const CHARGED_COST = 5;

	Default
	{
		Tag "PPC";
		Weapon.SlotNumber 8;
		Weapon.SelectionOrder 800;
		CxWeapon.MagSize 20;
		CxWeapon.SpareType "CxCellPPC";
		Inventory.PickupMessage "";
		Inventory.PickupSound "cx/pickup";
	}

	action void CxBolt(class<Actor> bolt, int cost)
	{
		CxMissile(bolt);
		CxFeel(cost > 1 ? 3.0 : 0.5, false, false, 0x40E0FF);
		invoker.loaded -= cost;
		A_StartSound("cx/hiss", CHAN_WEAPON);
		A_AlertMonsters();
	}

	States
	{
	Spawn:
		CXPK O -1;
		Stop;
	Ready:
		CXPP A 1 A_WeaponReady(WRF_ALLOWRELOAD);
		Loop;
	Select:
		CXPP A 1 A_Raise(10);
		Loop;
	Deselect:
		CXPP A 1 A_Lower(10);
		Loop;
	Fire:
		CXPP A 0 CxNeedRound();
		CXPP B 3 Bright CxBolt("CxPPCBolt", 1);
		CXPP E 3;
		CXPP A 4;
		Goto Ready;
	AltFire:
		CXPP A 0 A_JumpIf(invoker.loaded < CHARGED_COST, "Empty");
		CXPP F 14 A_StartSound("cx/hiss", CHAN_WEAPON);
		CXPP B 4 Bright CxBolt("CxPPCCharged", CHARGED_COST);
		CXPP E 6;
		CXPP F 8;
		CXPP A 10;
		Goto Ready;
	Melee:
		CXPP F 4 A_StartSound("cx/stab", CHAN_WEAPON);
		CXPP D 8 CxStrike(40, 64);
		CXPP F 4;
		CXPP A 10;
		Goto Ready;
	Empty:
		CXPP A 10 A_StartSound("cx/empty", CHAN_WEAPON);
		Goto Ready;
	Reload:
		CXPP A 0 CxCanReload();
		CXPP G 8 A_StartSound("cx/reload", CHAN_WEAPON);
		CXPP H 12;
		CXPP K 18;
		CXPP H 12;
		CXPP I 8;
		CXPP F 4;
		CXPP A 0 CxSwapMagazine();
		Goto Ready;
	}
}
