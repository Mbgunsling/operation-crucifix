// Spare magazines and loose shells. Each is an inventory count.
class CxSpare : Inventory
{
	Default
	{
		Inventory.PickupSound "cx/pickup";
	}
}

class CxMagMSP : CxSpare
{
	Default { Inventory.MaxAmount 8; Inventory.PickupMessage ""; }
	States { Spawn: CXPK A -1; Stop; }
}

class CxMagMBR : CxSpare
{
	Default { Inventory.MaxAmount 8; Inventory.PickupMessage ""; }
	States { Spawn: CXPK B -1; Stop; }
}

class CxShell12 : CxSpare
{
	Default { Inventory.Amount 5; Inventory.MaxAmount 40; Inventory.PickupMessage ""; }
	States { Spawn: CXPK C -1; Stop; }
}

class CxDrumMG : CxSpare
{
	Default { Inventory.MaxAmount 3; Inventory.PickupMessage ""; }
	States { Spawn: CXPK D -1; Stop; }
}

class CxShell410 : CxSpare
{
	Default { Inventory.Amount 3; Inventory.MaxAmount 18; Inventory.PickupMessage ""; }
	States { Spawn: CXPK E -1; Stop; }
}
