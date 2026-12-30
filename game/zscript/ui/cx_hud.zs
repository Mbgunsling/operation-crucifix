// Heads-up display, drawn from pictures: health bar, the weapon in hand with
// its rounds and spare magazines, the grenade in use, the wrist shotgun's
// three chambers, the current objective and the radio.
class CxStatusBar : BaseStatusBar
{
	HUDFont textFont;

	override void Init()
	{
		Super.Init();
		SetSize(0, 640, 400);
		textFont = HUDFont.Create(Font.GetFont("cxsmall"));
	}

	// A number in the display's own digits, right edge at x.
	void CxNumber(int n, double x, double y, int flags, double size = 1.0)
	{
		n = max(0, n);
		do
		{
			x -= 12 * size;
			DrawImage(String.Format("CXD%d", n % 10), (x, y), flags | DI_ITEM_LEFT_TOP, scale: (size, size));
			n /= 10;
		} while (n > 0);
	}

	override void Draw(int state, double TicFrac)
	{
		Super.Draw(state, TicFrac);
		if (state == HUD_None)
		{
			return;
		}
		BeginHUD(1.0, true, 640, 400);
		let p = CxPathfinder(CPlayer.mo);
		if (p == null)
		{
			return;
		}
		if (p.inBrief)
		{
			Fill(Color(255, 8, 10, 12), -2000, -2000, 4000, 4000, DI_SCREEN_CENTER);
			DrawImage(p.briefPic, (0, 0), DI_SCREEN_CENTER | DI_ITEM_CENTER);
			return;
		}
		let amr = CxAMR(CPlayer.ReadyWeapon);
		if (amr != null && amr.scoped)
		{
			// The sight picture: a round view in a black tube, with the reticle.
			int sw = Screen.GetWidth(), sh = Screen.GetHeight();
			int x0 = (sw - sh) / 2;
			Screen.DrawTexture(TexMan.CheckForTexture("CXSCOPE"), false, x0, 0, DTA_DestWidth, sh, DTA_DestHeight, sh);
			if (x0 > 0)
			{
				Screen.Dim(0x000000, 1.0, 0, 0, x0 + 1, sh);
				Screen.Dim(0x000000, 1.0, x0 + sh - 1, 0, sw - x0 - sh + 1, sh);
			}
		}
		else if (crosshair == 0)        // the engine draws its own when the player has one switched on
		{
			DrawImage("CXCROSS", (0, 0), DI_SCREEN_CENTER | DI_ITEM_CENTER);
		}

		int lt = DI_SCREEN_LEFT_TOP | DI_ITEM_LEFT_TOP;
		if (p.objective.Length() > 0)
		{
			DrawImage("CXHOB", (8, 8), lt);
			DrawImage("CXMARK", (20, 16), lt);
			DrawString(textFont, p.objective, (40, 11), DI_SCREEN_LEFT_TOP, Font.CR_UNTRANSLATED);
		}
		if (p.timerTics > 0)		// the fuse, top centre
		{
			int secs = (p.timerTics + 34) / 35;
			DrawImage("CXHPR", (-60, 8), DI_SCREEN_TOP | DI_SCREEN_HCENTER | DI_ITEM_LEFT_TOP, scale: (0.47, 0.6));
			CxNumber(secs / 60, -14, 16, DI_SCREEN_TOP | DI_SCREEN_HCENTER);
			CxNumber(secs % 60 / 10, 14, 16, DI_SCREEN_TOP | DI_SCREEN_HCENTER);
			CxNumber(secs % 10, 26, 16, DI_SCREEN_TOP | DI_SCREEN_HCENTER);
			Fill(Color(255, 240, 235, 223), -8, 21, 4, 4, DI_SCREEN_TOP | DI_SCREEN_HCENTER);
			Fill(Color(255, 240, 235, 223), -8, 31, 4, 4, DI_SCREEN_TOP | DI_SCREEN_HCENTER);
		}
		if (p.radioTics > 0)
		{
			DrawImage("CXHOB", (8, 42), lt);
			DrawImage("CXRAD", (19, 50), lt);
			DrawString(textFont, p.radioLine, (40, 45), DI_SCREEN_LEFT_TOP, Font.CR_UNTRANSLATED);
		}
		if (CPlayer.health <= 0)
		{
			DrawImage("CXHOB", (0, 40), DI_SCREEN_CENTER | DI_ITEM_CENTER);
			DrawString(textFont, "FIRE: BACK TO CHECKPOINT", (0, 29), DI_SCREEN_CENTER | DI_TEXT_ALIGN_CENTER, Font.CR_UNTRANSLATED);
		}
		if (p.canUse)
		{
			DrawImage("CXHOB", (0, 40), DI_SCREEN_CENTER | DI_ITEM_CENTER);
			DrawString(textFont, "F: USE", (0, 29), DI_SCREEN_CENTER | DI_TEXT_ALIGN_CENTER, Font.CR_UNTRANSLATED);
		}
		if (p.banner.Length() > 0)
		{
			DrawImage("CXDONE", (0, -60), DI_SCREEN_CENTER | DI_ITEM_CENTER);
		}

		// health: ten segments, red when low
		int lb = DI_SCREEN_LEFT_BOTTOM | DI_ITEM_LEFT_TOP;
		DrawImage("CXHPL", (8, -48), lb);
		DrawImage("CXMED", (18, -39), lb);
		int hp = max(0, CPlayer.health);
		int lit = (hp + 9) / 10;
		for (int i = 0; i < 10; i++)
		{
			DrawImage(i >= lit ? "CXSEG0" : (hp <= 30 ? "CXSEG2" : "CXSEG1"), (48 + i * 11, -36), lb);
		}
		CxNumber(hp, 202, -38, DI_SCREEN_LEFT_BOTTOM);

		// armour: the same ten segments, in steel, above the health
		DrawImage("CXHPL", (8, -92), lb);
		DrawImage("CXARM", (18, -83), lb);
		int plate = GetArmorAmount();
		int plateLit = (plate + 9) / 10;
		for (int i = 0; i < 10; i++)
		{
			DrawImage(i >= plateLit ? "CXSEG0" : "CXSEG3", (48 + i * 11, -80), lb);
		}
		CxNumber(plate, 202, -82, DI_SCREEN_LEFT_BOTTOM);

		// weapon, rounds, spare magazines
		int rb = DI_SCREEN_RIGHT_BOTTOM | DI_ITEM_LEFT_TOP;
		DrawImage("CXHPR", (-256, -74), rb);
		let w = CxWeapon(CPlayer.ReadyWeapon);
		if (w != null)
		{
			int kind = (w is "CxMSP") ? 0 : (w is "CxMBR") ? 1 : (w is "CxM1897") ? 2 : (w is "CxHMAW") ? 4 : (w is "CxMGL") ? 5 : (w is "CxAMR") ? 6 : (w is "CxPPC") ? 7 : 3;
			DrawImage(String.Format("CXWI%d", kind), (-242, -68), rb);
			CxNumber(w.loaded, -106, -66, DI_SCREEN_RIGHT_BOTTOM);
			int spare = p.CountInv(w.spareType);
			if (kind == 2)
			{
				DrawImage("CXSH1", (-96, -62), rb);
				CxNumber(spare, -52, -66, DI_SCREEN_RIGHT_BOTTOM);
			}
			else
			{
				for (int i = 0; i < min(spare, 10); i++)
				{
					DrawImage("CXMAG", (-98 + i * 8, -62), rb);
				}
			}
		}
		// grenade in use and how many
		DrawImage(String.Format("CXGI%d", p.grenadeType), (-240, -42), rb);
		CxNumber(p.CxGrenadeCount(), -190, -38, DI_SCREEN_RIGHT_BOTTOM);
		// wrist shotgun: three chambers, then loose shells
		for (int i = 0; i < 3; i++)
		{
			DrawImage(i < p.wristLoaded ? "CXSH1" : "CXSH0", (-150 + i * 12, -36), rb, scale: (1.5, 1.5));
		}
		CxNumber(p.CountInv("CxShell410"), -72, -38, DI_SCREEN_RIGHT_BOTTOM);
	}
}

// Keys that are not held buttons arrive here as named events.
class CxInput : EventHandler
{
	override void NetworkProcess(ConsoleEvent e)
	{
		let p = CxPathfinder(players[e.Player].mo);
		if (p == null || p.health <= 0)
		{
			return;
		}
		if (e.Name ~== "cx_grenade")
		{
			// Held with the sprint key, the grenade key changes type instead.
			if (p.player.cmd.buttons & BT_USER1)
			{
				p.CxNextGrenade();
			}
			else
			{
				p.CxThrowGrenade();
			}
		}
		else if (e.Name ~== "cx_nextgrenade")
		{
			p.CxNextGrenade();
		}
		else if (e.Name ~== "cx_wrist")
		{
			p.CxFireWrist();
		}
		else if (e.Name ~== "cx_grapple")
		{
			p.CxGrapple();
		}
		else if (e.Name ~== "cx_melee")
		{
			p.CxMelee();
		}
	}
}
