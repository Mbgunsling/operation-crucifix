// Firing feel: spent cases, muzzle smoke, tracers, impact sparks. Techniques
// studied in Project Brutality (view punch, short two-step recoil, spinning
// cases, flash light); the code here is our own.

// A spent case: thrown out to the right, spins, bounces, then lies still and fades.
class CxCasing : Actor
{
	Default
	{
		Radius 2;
		Height 2;
		Scale 0.5;
		Gravity 0.7;
		BounceType "Doom";
		BounceFactor 0.45;
		WallBounceFactor 0.45;
		BounceCount 3;
		+MISSILE
		+NOBLOCKMAP
		+THRUACTORS
		+NOTELEPORT
		+ROLLSPRITE
		+ROLLCENTER
	}

	double spin;

	override void PostBeginPlay()
	{
		Super.PostBeginPlay();
		spin = frandom(18, 50) * (random(0, 1) ? 1 : -1);
	}

	override void Tick()
	{
		Super.Tick();
		if (!InStateSequence(CurState, ResolveState("Death")))
		{
			roll += spin;
		}
	}

	States
	{
	Spawn:
		CXCS A 1;
		Loop;
	Death:
		CXCS A 140 { roll = frandom(-8, 8); }
		CXCS A 1 A_FadeOut(0.08);
		Wait;
	}
}

// A wisp at the muzzle after each shot.
class CxMuzzleSmoke : Actor
{
	Default
	{
		+NOINTERACTION
		+FORCEXYBILLBOARD
		RenderStyle "Translucent";
		Alpha 0.22;
		Scale 0.07;
	}

	States
	{
	Spawn:
		CXSM A 1 { A_FadeOut(0.016); scale *= 1.07; vel *= 0.9; vel.z += 0.03; }
		Loop;
	}
}

// A streak of light along the path of a round. Dies where the round landed.
class CxTracer : Actor
{
	const SPEED = 150.0;

	int life;

	Default
	{
		+NOINTERACTION
		+FORCEXYBILLBOARD
		+BRIGHT
		RenderStyle "Add";
		Scale 0.35;
		Alpha 0.9;
	}

	override void Tick()
	{
		Super.Tick();
		if (--life < 0)
		{
			Destroy();
		}
	}

	States
	{
	Spawn:
		CXPF A -1 Bright;
		Stop;
	}
}
