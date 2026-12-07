// Cancel system bookkeeping tokens, read only by CountInv.
// The base duplicates Arcade Doom's csh_Delayer so the cancel system has no compile-time link to it.
class Cancel_Delayer : Inventory
{
	property LifeSpan: lifeSpan;
	int lifeSpan;

	private int age;

	Default
	{
		Cancel_Delayer.LifeSpan 0;
		Inventory.MaxAmount 1;
	}

	override void DoEffect()
	{
		super.DoEffect();

		age--;
		if (age <= 0)
			DepleteOrDestroy();
	}

	override void AttachToOwner(Actor other)
	{
		super.AttachToOwner(other);
		age = lifeSpan;
	}

	override bool HandlePickup(Inventory item)
	{
		// Every held item sees every give (inventory.zs, CallHandlePickup).
		if (item.GetClass() == GetClass()) age = lifeSpan;
		return super.HandlePickup(item);
	}
}

// Limits how often one monster is stunned; Cancel_Controller tests against MaxAmount 3.
class Cancel_CritDelay : Cancel_Delayer
{
	Default
	{
		Cancel_Delayer.LifeSpan 15;
		Inventory.MaxAmount 3;
	}
}

// Marks the stun tic so a stun multiplies one hit once.
class Cancel_JustStunned : Cancel_Delayer
{
	Default
	{
		Cancel_Delayer.LifeSpan 2;
	}
}

// Sprite-frame name a State draws, or "". A local copy of CSH_TallyArt.FromState.
// Call after WorldLoaded: at OnRegister ValidateSpriteFrame fails for every state.
class Cancel_Art
{
	clearscope static String FromState(State s)
	{
		if(!s || !s.ValidateSpriteFrame()) return "";

		TextureID tex = s.GetSpriteTexture(0);
		if(!tex.IsValid()) return "";

		// A missing sprite resolves to TNT1A0, which draws an empty cell.
		String n = TexMan.GetName(tex);
		if(n.Length() == 0 || n.MakeUpper() == "TNT1A0") return "";

		return n;
	}
}
