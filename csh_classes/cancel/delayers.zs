// The cancel system's own bookkeeping tokens.
//
// These used to inherit Arcade Doom's csh_Delayer, whose other subclasses
// (csh_ChainGuard, csh_Hitmarker, csh_HeadshotDelayer) stay in that mod. A
// subclass here of a base there is a compile-time link in exactly the
// direction this split exists to remove, so the cancel system carries its own
// base. It is thirty lines; sharing them would cost a dependency.
//
// Behaviour is identical to the original base - do not add flags it did not
// have, the tokens are read by CountInv and nothing else touches them.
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
		age = lifeSpan;
		return super.HandlePickup(item);
	}
}

// Anticheese: bounds how often one monster can be stunned. MaxAmount 3 is the
// count Cancel_Controller tests against.
class Cancel_CritDelay : Cancel_Delayer
{
	Default
	{
		Cancel_Delayer.LifeSpan 15;
		Inventory.MaxAmount 3;
	}
}

// "Stunned this tic", so a stun cannot multiply the same hit twice.
class Cancel_JustStunned : Cancel_Delayer
{
	Default
	{
		Cancel_Delayer.LifeSpan 2;
	}
}

// The sprite-frame name a State draws, or "".
//
// A copy of Arcade Doom's CSH_TallyArt.FromState. Calling that one would be a
// static call into a class that stays in that mod - a compile-time link in the
// direction this split removes - and it is eleven pure lines. Duplicating them
// is cheaper than the dependency, same as the delayer base above.
//
// Callers must not run this before WorldLoaded: sprite data is not set up at
// OnRegister, so ValidateSpriteFrame fails for every state and this returns ""
// for all of them.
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
