// Mk 5 Modular Grenade. Eight payloads: HE frag, concussion with EMP, flash,
// IR smoke, flare, chaff, foam and plasma. (The armory's tenth, nanite, is not
// used in this game; EMP is part of the concussion grenade.)

class CxGrenadeItem : Inventory
{
	Default
	{
		Inventory.MaxAmount 4;
		Inventory.PickupSound "cx/pickup";
	}
}

class CxGrenFrag : CxGrenadeItem
{
	Default { Inventory.PickupMessage ""; }
	States { Spawn: CXGR A -1; Stop; }
}

class CxGrenConc : CxGrenadeItem
{
	Default { Inventory.PickupMessage ""; }
	States { Spawn: CXGR B -1; Stop; }
}

class CxGrenFlash : CxGrenadeItem
{
	Default { Inventory.PickupMessage ""; }
	States { Spawn: CXGR C -1; Stop; }
}

class CxGrenSmoke : CxGrenadeItem
{
	Default { Inventory.PickupMessage ""; }
	States { Spawn: CXGR D -1; Stop; }
}

class CxGrenFlare : CxGrenadeItem
{
	Default { Inventory.PickupMessage ""; }
	States { Spawn: CXGR E -1; Stop; }
}

class CxGrenChaff : CxGrenadeItem
{
	Default { Inventory.PickupMessage ""; }
	States { Spawn: CXGR F -1; Stop; }
}

class CxGrenFoam : CxGrenadeItem
{
	Default { Inventory.PickupMessage ""; }
	States { Spawn: CXGR G -1; Stop; }
}

class CxGrenPlasma : CxGrenadeItem
{
	Default { Inventory.PickupMessage ""; }
	States { Spawn: CXGR H -1; Stop; }
}

// The thrown grenade. It bounces, comes to rest, and goes off when the fuse runs
// out, wherever it is. Each payload supplies its own Boom state.
class CxGrenade : Actor
{
	const FUSE_TICS = 105;

	int fuse;

	Default
	{
		Radius 4;
		Height 6;
		Speed 26;
		Damage 0;
		Projectile;
		-NOGRAVITY
		Gravity 0.7;
		BounceType "Doom";
		BounceFactor 0.45;
		WallBounceFactor 0.45;
		BounceCount 8;
		BounceSound "cx/bounce";
	}

	override void PostBeginPlay()
	{
		Super.PostBeginPlay();
		fuse = FUSE_TICS;
	}

	override void Tick()
	{
		Super.Tick();
		if (fuse > 0 && !IsFrozen())
		{
			fuse--;
			if (fuse == 0)
			{
				bMissile = false;
				Vel = (0, 0, 0);
				SetStateLabel("Boom");
			}
		}
	}

	States
	{
	Spawn:
		CXGR A -1;
		Stop;
	Death:
		"####" "#" -1;
		Stop;
	Boom:
		TNT1 A 1;
		Stop;
	}
}

class CxShotFrag : CxGrenade
{
	const BLAST_DAMAGE = 160;
	const BLAST_RADIUS = 320;		// 10 m at 32 units to the metre
	const BLAST_FULL = 96;			// full damage inside 3 m, falling away to the edge

	States
	{
	Spawn:
		CXGR A -1;
		Stop;
	Boom:
		CXEX A 0 A_StartSound("cx/boom", CHAN_BODY);
		CXEX A 0 A_AlertMonsters();
		CXEX A 5 Bright A_Explode(BLAST_DAMAGE, BLAST_RADIUS, XF_HURTSOURCE, false, BLAST_FULL);
		CXEX A 5 Bright A_SetRenderStyle(0.5, STYLE_Translucent);
		Stop;
	}
}

class CxShotConc : CxGrenade
{
	const BLAST_DAMAGE = 40;
	const BLAST_RADIUS = 320;
	const PUSH = 6000;

	States
	{
	Spawn:
		CXGR B -1;
		Stop;
	Boom:
		CXEX A 0 A_StartSound("cx/boom", CHAN_BODY);
		CXEX A 0 A_AlertMonsters();
		CXEX A 0 A_RadiusThrust(PUSH, BLAST_RADIUS, RTF_AFFECTSOURCE);
		CXEX A 4 Bright A_Explode(BLAST_DAMAGE, BLAST_RADIUS);
		Stop;
	}
}

class CxShotFlash : CxGrenade
{
	const BLIND_RANGE = 640;
	const BLIND_TICS = 120;
	const SOLDIER_BLIND_TICS = 175;

	// Whites out the view of any player who can see the grenade, and blinds
	// every soldier who can.
	void CxFlash()
	{
		let all = ThinkerIterator.Create("CxSoldier");
		CxSoldier soldier;
		while (soldier = CxSoldier(all.Next()))
		{
			if (Distance3D(soldier) < BLIND_RANGE && CheckSight(soldier))
			{
				soldier.CxBlind(SOLDIER_BLIND_TICS);
			}
		}
		for (int i = 0; i < MAXPLAYERS; i++)
		{
			if (!playeringame[i] || players[i].mo == null)
			{
				continue;
			}
			let mo = players[i].mo;
			if (Distance3D(mo) < BLIND_RANGE && CheckSight(mo))
			{
				mo.A_SetBlend("FFFFFF", 1.0, BLIND_TICS);
			}
		}
	}

	States
	{
	Spawn:
		CXGR C -1;
		Stop;
	Boom:
		CXFL A 0 A_StartSound("cx/flash", CHAN_BODY);
		CXFL A 0 A_AlertMonsters();
		CXFL A 4 Bright CxFlash();
		Stop;
	}
}

class CxShotSmoke : CxGrenade
{
	const PUFF_COUNT = 100;

	int puffs;
	class<Actor> puffType;

	override void PostBeginPlay()
	{
		Super.PostBeginPlay();
		puffType = CxPuffType();
	}

	virtual class<Actor> CxPuffType()
	{
		return "CxSmokePuff";
	}

	bool CxMoreSmoke()
	{
		puffs++;
		return puffs < PUFF_COUNT;
	}

	States
	{
	Spawn:
		CXGR D -1;
		Stop;
	Boom:
		CXGR D 0 A_StartSound("cx/hiss", CHAN_BODY);
	Smoke:
		CXGR D 5 A_SpawnItemEx(puffType, frandom(-56, 56), frandom(-56, 56), frandom(0, 40), 0, 0, 0.4);
		CXGR D 0 A_JumpIf(CxMoreSmoke(), "Smoke");
		Stop;
	}
}

class CxSmokePuff : Actor
{
	Default
	{
		+NOGRAVITY
		+NOBLOCKMAP
		+NOINTERACTION
		RenderStyle "Translucent";
		Alpha 0.7;
		Scale 1.5;
	}

	States
	{
	Spawn:
		CXSM A 3 A_FadeOut(0.01);
		Loop;
	}
}

// The thin wisp behind a rocket or a launched grenade: small and gone in a third of a second.
class CxTrailPuff : Actor
{
	Default
	{
		+NOGRAVITY
		+NOBLOCKMAP
		+NOINTERACTION
		RenderStyle "Translucent";
		Alpha 0.45;
		Scale 0.22;
	}

	States
	{
	Spawn:
		CXSM A 2 A_FadeOut(0.08);
		Loop;
	}
}

class CxShotFlare : CxGrenade
{
	const BURN_TICS = 1050;

	States
	{
	Spawn:
		CXGR E -1;
		Stop;
	Boom:
		CXFL A 0 A_StartSound("cx/hiss", CHAN_BODY);
		CXFL A 0 A_AttachLight('cxflare', DynamicLight.PointLight, "FFD9A0", 320, 320);
		CXFL A BURN_TICS Bright;
		Stop;
	}
}

// Chaff: a cloud like IR smoke. It will also stop homing weapons locking on,
// once something in the game fires them.
class CxShotChaff : CxShotSmoke
{
	override class<Actor> CxPuffType()
	{
		return "CxChaffPuff";
	}

	States
	{
	Spawn:
		CXGR F -1;
		Stop;
	Boom:
		CXGR F 0 A_StartSound("cx/hiss", CHAN_BODY);
		Goto Smoke;
	}
}

class CxChaffPuff : CxSmokePuff
{
	States
	{
	Spawn:
		CXCH A 3 Bright A_FadeOut(0.01);
		Loop;
	}
}

// Foam: a pile of construction-foam orbs, as a barrier, an obstacle or a step
// up. Each orb can be shot out of the pile.
class CxShotFoam : CxGrenade
{
	States
	{
	Spawn:
		CXGR G -1;
		Stop;
	Boom:
		TNT1 A 0 A_StartSound("cx/hiss", CHAN_BODY);
		TNT1 A 0 A_SpawnItemEx("CxFoamOrb", 0, 0, 0);
		TNT1 A 0 A_SpawnItemEx("CxFoamOrb", 44, 0, 0);
		TNT1 A 0 A_SpawnItemEx("CxFoamOrb", -44, 0, 0);
		TNT1 A 0 A_SpawnItemEx("CxFoamOrb", 0, 44, 0);
		TNT1 A 0 A_SpawnItemEx("CxFoamOrb", 0, -44, 0);
		TNT1 A 0 A_SpawnItemEx("CxFoamOrb", 22, 22, 40);
		TNT1 A 1 A_SpawnItemEx("CxFoamOrb", -22, -22, 40);
		Stop;
	}
}

class CxFoamOrb : Actor
{
	Default
	{
		Health 60;
		Radius 22;
		Height 40;
		Mass 100000;
		+SOLID
		+SHOOTABLE
		+NOBLOOD
		+DONTTHRUST
	}

	States
	{
	Spawn:
		CXFM A -1;
		Stop;
	Death:
		CXFM A 3 A_NoBlocking();
		Stop;
	}
}

// Plasma: the napalm grenade. Its fire is cyan.
class CxShotPlasma : CxGrenade
{
	States
	{
	Spawn:
		CXGR H -1;
		Stop;
	Boom:
		TNT1 A 0 A_StartSound("cx/boom", CHAN_BODY);
		TNT1 A 0 A_AlertMonsters();
		TNT1 A 0 A_SpawnItemEx("CxPlasmaFire", 0, 0, 0, 0, 0, 0, 0, SXF_TRANSFERPOINTERS);
		TNT1 AAAAAAAAAA 0 A_SpawnItemEx("CxPlasmaFire", frandom(-80, 80), frandom(-80, 80), 0,
			0, 0, 0, 0, SXF_TRANSFERPOINTERS);
		TNT1 A 1;
		Stop;
	}
}

class CxPlasmaFire : Actor
{
	const BURNS = 46;
	const BLAST_DAMAGE = 5;
	const REACH = 56;

	int burned;

	bool CxStillBurning()
	{
		burned++;
		return burned < BURNS;
	}

	Default
	{
		+NOBLOCKMAP
		RenderStyle "Add";
	}

	States
	{
	Spawn:
		CXPL A 0 NoDelay A_AttachLight('cxplasma', DynamicLight.PointLight, "40E0FF", 96, 96);
	Burn:
		CXPL A 6 Bright A_Explode(BLAST_DAMAGE, REACH);
		CXPL A 0 A_JumpIf(CxStillBurning(), "Burn");
		Stop;
	}
}
