// Cancel-system self-checks, printed with the rest of csh_selftest (CSH_Diagnostics.Run).
class Cancel_SelfTest
{
	play static void Run()
	{
		IntentKeys();
		BossCoverage();
		AttackMastery();
		CancelRoutes();
	}

	// Spawnable +BOSS countkill classes with at least one attack the intent chain knows.
	// Measured: PB_CyberdemonGK CyberBall speed 20 (parry_maxspeed 56), six attacks with
	// 5-24 tic leads; PB_MastermindGK is hitscan on a 1-tic lead.
	// Health > 100000 excludes PB scenery (99999 and 1e12 markers).
	play static void BossCoverage()
	{
		let chain = Cancel_IntentChain(StaticEventHandler.Find("Cancel_IntentChain"));
		if(!chain) return;

		int bosses = 0, covered = 0, knownRows = 0;
		String thin = "";

		for(int i = 0; i < AllActorClasses.Size(); i++)
		{
			let c = AllActorClasses[i];
			let d = GetDefaultByType(c);

			if(!d || !d.bISMONSTER || !d.bCOUNTKILL || !d.bBOSS) continue;
			if(d.health > 100000) continue;

			// Skip replaced classes; only spawnable bosses count (actor.zs:685).
			if(Actor.GetReplacement(c) != c) continue;

			bosses++;

			// Ask the chain's loaded table: PB uses 127 attack labels, some states sit past
			// index 32, and labels cannot be enumerated at runtime (p_states.cpp:1136-1143).
			int known = chain.RowsFor(c.GetClassName());

			knownRows += known;

			if(known > 0) covered++;
			else if(thin.Length() < 220)
				thin = thin .. (thin.Length() > 0 ? ", " : "") .. c.GetClassName();
		}

		Console.Printf("\cjcancel bosses\c- %d on this stack, %d with an attack "
					   "the chain knows (%d rows)%s",
					   bosses, covered, knownRows,
					   thin.Length() > 0 ? String.Format(" \cg| no coverage: %s\c-", thin) : "");
	}

	// Cancelled attacks this session against distinct known attack keys on the loaded stack.
	// Numerator is Cancel_IntentChain.cancelledKeys (session-scoped).
	play static void AttackMastery()
	{
		let chain = Cancel_IntentChain(StaticEventHandler.Find("Cancel_IntentChain"));
		if(!chain) return;

		Map<int, int> known;
		int total = 0;

		for(int i = 0; i < AllActorClasses.Size(); i++)
		{
			let c = AllActorClasses[i];
			let d = GetDefaultByType(c);

			if(!d || !d.bISMONSTER || !d.bCOUNTKILL) continue;
			if(d.health > 100000) continue;

			for(int which = 0; which < 2; which++)
			{
				// A StateLabel binds at compile time; a runtime-chosen label needs FindStateByString.
				State st = d.FindStateByString(which == 0 ? "Missile" : "Melee");

				for(int n = 0; n < 24 && st; n++, st = st.NextState)
				{
					int k = Cancel_IntentTracker.KeyForClass(c, st);
					if(k == 0) continue;
					if(chain.Lead(k) < 0 || known.CheckKey(k)) continue;

					known.Insert(k, 1);
					total++;
				}
			}
		}

		int got = chain.CancelledCount();

		// The numerator can exceed the denominator when the chain forgets a cancelled key; left unclamped.
		String pct = (total > 0)
					 ? String.Format("%.0f%%", 100.0 * got / total)
					 : "-";

		Console.Printf("\cjcancel mastery\c- cancelled %d of the %d attacks "
					   "this stack can offer (%s)%s",
					   got, total, pct,
					   got > total ? " \cg| more cancelled than the chain now "
								     "names - it has forgotten some\c-" : "");
	}

	// Cancel-gate fist allow-list (score.txt:826-882); a renamed PB class silently disables
	// its route. A switch because a static const array is unreadable from a static function.
	const CANCEL_FISTS = 7;

	clearscope static Name FistName(int i)
	{
		switch(i)
		{
			case 0: return 'MeleeStrike1';
			case 1: return 'MeleeStrike2';
			case 2: return 'MeleeStrike1Smash';
			case 3: return 'MeleeStrike2Smash';
			case 4: return 'MeleeStrikeSuperHook';
			case 5: return 'BloodPunchPuff';
			case 6: return 'BPImpactPuff';
		}
		return 'None';
	}

	// Checks that the allow-listed class names exist; MeleeMove needs a live inflictor.
	play static void CancelRoutes()
	{
		// Identifiers are case-insensitive; a local named `fists` would collide with FISTS.
		int kicks = 0, knives = 0, fistHits = 0;
		String missing = "";

		for(int i = 0; i < AllActorClasses.Size(); i++)
		{
			String cn = String.Format("%s", AllActorClasses[i].GetClassName());
			cn = cn.MakeLower();

			if(cn.IndexOf("kick") >= 0) kicks++;
			if(cn.IndexOf("knife") >= 0) knives++;
		}

		for(int n = 0; n < CANCEL_FISTS; n++)
		{
			Name want = FistName(n);
			bool found = false;

			for(int i = 0; i < AllActorClasses.Size() && !found; i++)
				if(AllActorClasses[i].GetClassName() == want)
					found = true;

			if(found) fistHits++;
			else if(missing.Length() < 90)
				missing = missing .. (missing.Length() > 0 ? ", " : "") .. want;
		}

		Console.Printf("\cjcancel routes\c- %d kick classes, %d knife, %d of "
					   "%d fists present%s | groin route is PB's own 'Dick' "
					   "damage type",
					   kicks, knives, fistHits, CANCEL_FISTS,
					   missing.Length() > 0
						   ? String.Format(" \cg| absent: %s\c-", missing)
						   : "");

		GateCheck();
	}

	// Exercises the cancel gate's damage-type routes with a null inflictor; the gate
	// otherwise runs only on a hit inside a window.
	play static void GateCheck()
	{
		int bad = 0;

		if(Cancel_Controller.MeleeMove('Kick', null) != Cancel_Controller.CANCEL_KICK)     bad++;
		if(Cancel_Controller.MeleeMove('LowKick', null) != Cancel_Controller.CANCEL_KICK)  bad++;
		if(Cancel_Controller.MeleeMove('Normal', null) != Cancel_Controller.CANCEL_NONE)   bad++;

		// 'Dick' is the groin route and must classify as no melee move.
		if(Cancel_Controller.MeleeMove('Dick', null) != Cancel_Controller.CANCEL_NONE)     bad++;

		// Other PB zones are ordinary hits.
		if(Cancel_Controller.MeleeMove('Head', null) != Cancel_Controller.CANCEL_NONE)     bad++;
		if(Cancel_Controller.MeleeMove('Leg', null) != Cancel_Controller.CANCEL_NONE)      bad++;

		// CancelRoute (classifier plus cvars) is checked only while every route is enabled.
		String note = "";

		if(csh_cancel_deliberate && csh_cancel_on_groin && csh_cancel_on_melee)
		{
			if(Cancel_Controller.CancelRoute('Dick', null) != Cancel_Controller.CANCEL_GROIN) bad++;
			if(Cancel_Controller.CancelRoute('Kick', null) != Cancel_Controller.CANCEL_KICK)  bad++;

			// Gunfire inside an open window earns no cancel.
			if(Cancel_Controller.CancelRoute('Normal', null) != Cancel_Controller.CANCEL_NONE) bad++;
			if(Cancel_Controller.CancelRoute('Head', null) != Cancel_Controller.CANCEL_NONE)   bad++;

			// The groin roll is applied at the call site; check GroinTakes at both edges of the threshold.
			int pc = clamp(csh_cancel_groin_chance, 0, 100);

			if(pc > 0 && !Cancel_Controller.GroinTakes(pc))       bad++;
			if(pc < 100 && Cancel_Controller.GroinTakes(pc + 1))  bad++;
		}
		else
			note = " \cg| not fully checked: a route is switched off\c-";

		Console.Printf("\cjcancel gate\c- %s%s | earned-only %s, melee %s, "
					   "groin %s at %d%%",
					   bad == 0 ? "all routes answer correctly"
								: String.Format("\cg%d WRONG ANSWERS\c-", bad),
					   note,
					   csh_cancel_deliberate ? "on" : "OFF",
					   csh_cancel_on_melee ? "on" : "off",
					   csh_cancel_on_groin ? "on" : "off",
					   clamp(csh_cancel_groin_chance, 0, 100));
	}

	play static void IntentKeys()
	{
		// Counts intent-key hash collisions across all monster attack states. KeyFor hashes
		// class name index, sprite, frame and duration into 32 bits; a collision gives
		// one attack the wrong countdown. FName indices vary per session by load order.
		// hash -> first class:sprite:frame:tics; only a different one counts as a collision.
		Map<int, String> keys;
		int keyed = 0, distinct = 0, dupes = 0;
		String dupeOf = "";

		for(int i = 0; i < AllActorClasses.Size(); i++)
		{
			let c = AllActorClasses[i];
			let d = GetDefaultByType(c);
			if(!d || !d.bISMONSTER) continue;

			for(int which = 0; which < 2; which++)
			{
				// A runtime-chosen label needs FindStateByString (actor.zs:823-824).
				State st = d.FindStateByString(which == 0 ? "Missile" : "Melee");

				for(int n = 0; n < 24 && st; n++, st = st.NextState)
				{
					int k = Cancel_IntentTracker.KeyForClass(c, st);
					if(k == 0) continue;

					keyed++;

					String triple = String.Format("%s:%d:%d:%d",
												  c.GetClassName(), int(st.sprite),
												  st.Frame & 31, st.Tics);

					if(!keys.CheckKey(k))
					{
						distinct++;
						keys.Insert(k, triple);
					}
					else if(keys.Get(k) != triple)
					{
						dupes++;
						if(dupeOf.Length() == 0)
							dupeOf = triple .. " vs " .. keys.Get(k);
					}
				}
			}
		}

		Console.Printf("\cjarcade intent keys\c- %d attack states walked, %d distinct positions, %d hash collisions%s",
					   keyed, distinct, dupes,
					   dupes > 0 ? String.Format(" \cg(first: %s)\c-", dupeOf) : "");
	}
}
