// Bullet impact.
class CxPuff : Actor
{
	Default
	{
		+NOBLOCKMAP
		+NOGRAVITY
		+PUFFONACTORS
		+PUFFGETSOWNER
		RenderStyle "Add";
	}

	// A round from the marine keeps down every soldier it lands near.
	const NEAR_MISS = 96.0;

	void CxNearMiss()
	{
		for (int i = 0; i < 6; i++)			// sparks thrown back from the strike
		{
			A_SpawnParticle("FFD070", SPF_FULLBRIGHT, random(6, 12), frandom(1.5, 3), frandom(0, 360),
				0, 0, 0, frandom(0.5, 3), 0, frandom(0.5, 3.5), 0, 0, -0.35, 1.0, -1);
		}
		if (target == null || target.player == null)
		{
			return;
		}
		let all = ThinkerIterator.Create("CxSoldier");
		CxSoldier soldier;
		while (soldier = CxSoldier(all.Next()))
		{
			if (soldier.health > 0 && Distance3D(soldier) < NEAR_MISS)
			{
				soldier.CxSuppress();
			}
		}
	}

	States
	{
	Spawn:
		CXPF A 3 Bright NoDelay CxNearMiss();
		Stop;
	}
}

// Practice target for the test room. Falls when it has taken 100 damage, then
// stands back up.
class CxTarget : Actor
{
	Default
	{
		Health 100;
		Radius 16;
		Height 56;
		Mass 100000;
		+SHOOTABLE
		+SOLID
		+NOBLOOD
	}

	// Every hit that does not knock it down lights it up and sounds.
	override int DamageMobj(Actor inflictor, Actor source, int damage, Name mod, int flags, double angle)
	{
		int done = Super.DamageMobj(inflictor, source, damage, mod, flags, angle);
		if (health > 0)
		{
			SetStateLabel("Pain");
		}
		return done;
	}

	States
	{
	Spawn:
		CXTG A -1;
		Stop;
	Pain:
		CXTG C 8 Bright A_StartSound("cx/bounce", CHAN_BODY);
		Goto Spawn;
	Death:
		CXTG B 70 A_NoBlocking();
		CXTG B 0 A_SpawnItemEx("CxTarget");
		Stop;
	}
}

// Test room switch: a box that changes colour each time it is used.
class CxTestSwitch : Actor
{
	Default
	{
		Radius 16;
		Height 40;
		Scale 3;
		+SOLID
	}

	override bool Used(Actor user)
	{
		if (frame == 2)
		{
			SetStateLabel("On");
		}
		else
		{
			SetStateLabel("Spawn");
		}
		A_StartSound("cx/pickup", CHAN_BODY);
		return true;
	}

	States
	{
	Spawn:
		CXPK C -1;
		Stop;
	On:
		CXPK D -1 Bright;
		Stop;
	}
}

// One dot of the grappling line. The line is redrawn every tic.
class CxRopeBit : Actor
{
	Default
	{
		+NOBLOCKMAP
		+NOGRAVITY
		+NOINTERACTION
	}

	States
	{
	Spawn:
		CXRP A 2 Bright;
		Stop;
	}
}

// ---- Scenery -------------------------------------------------------------

class CxTree : Actor
{
	Default
	{
		Radius 8;       // the trunk only, so the marine does not catch on it
		Height 160;
		+SOLID
	}

	States
	{
	Spawn:
		CXTR A -1;
		Stop;
	}
}

class CxTreeBig : CxTree
{
	Default
	{
		Radius 12;
		Height 260;
		Scale 1.6;
	}
}

// Undergrowth: seen through, walked through.
class CxBush : Actor
{
	Default
	{
		Radius 12;
		Height 32;
		// In the block map so soldiers can find the bushes on a sight line.
		Scale 0.85;     // below the marine's eye line
	}

	States
	{
	Spawn:
		CXBU A -1;
		Stop;
	}
}

class CxFern : CxBush
{
	States
	{
	Spawn:
		CXFE A -1;
		Stop;
	}
}

class CxStump : Actor
{
	Default
	{
		Radius 12;
		Height 22;
	}

	States
	{
	Spawn:
		CXST A -1;
		Stop;
	}
}

class CxDeadTree : Actor
{
	Default
	{
		Radius 6;
		Height 150;
		+SOLID
	}

	States
	{
	Spawn:
		CXDT A -1;
		Stop;
	}
}

class CxBoulder : Actor
{
	Default
	{
		Radius 22;
		Height 34;
		+SOLID
	}

	States
	{
	Spawn:
		CXBO A -1;
		Stop;
	}
}

// The marine's drop pod, where it came down.
class CxDropPod : Actor
{
	Default
	{
		Radius 28;
		Height 96;
		+SOLID
	}

	States
	{
	Spawn:
		CXDP A -1;
		Stop;
	}
}

// A wooden crate that breaks when shot. Cover that does not last.
class CxCrate : Actor
{
	Default
	{
		Health 45;
		Radius 18;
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
		CXCR A -1;
		Stop;
	Death:
		CXCR B 0 A_StartSound("cx/break");
		CXCR B -1 A_NoBlocking();
		Stop;
	}
}

class CxLamp : Actor
{
	Default
	{
		Radius 6;
		Height 100;
		+SOLID
	}

	States
	{
	Spawn:
		CXLM A -1 Bright;
		Stop;
	}
}

class CxAntenna : Actor
{
	Default
	{
		Radius 10;
		Height 200;
		+SOLID
	}

	States
	{
	Spawn:
		CXAN A -1;
		Stop;
	}
}

// A place to set a demolition charge. Used once, like a console.
class CxChargePoint : CxConsole
{
	Default
	{
		Radius 14;
		Height 24;
	}

	States
	{
	Spawn:
		CXDC A -1;
		Stop;
	Done:
		CXDC B 8 Bright;
		CXDC C 8;
		Loop;
	}
}

class CxDishBlast : Actor
{
	Default
	{
		+NOGRAVITY
		+NOINTERACTION
		Scale 3.0;
	}

	States
	{
	Spawn:
		CXEX A 0 NoDelay A_StartSound("cx/boom", CHAN_BODY, 0, 1.0, ATTN_NONE);
		CXEX A 6 Bright;
		CXEX A 6 Bright A_SetRenderStyle(0.5, STYLE_Translucent);
		Stop;
	}
}
