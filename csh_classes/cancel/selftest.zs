// The intent chain's key-hash check.
//
// Lifted out of Arcade Doom's CSH_Diagnostics.SweepArt, which ran it at every
// WorldLoaded alongside that mod's own art sweep. It tests Cancel_IntentTracker's
// hash, so it belongs to the cancel system: arcade keeping it would be a
// compile-time call into a class that no longer lives there.
//
// Unchanged otherwise, including that it prints every map load - that is the
// behaviour it had, and this is the one check in the chain that is measurable
// without playing.
class Cancel_SelfTest
{
	// Boss coverage, measured on THIS stack rather than asserted: of the
	// bosses that can actually spawn, how many have at least one attack state
	// the chain can already name?
	//
	// MEASURED, 2026-11-17: parry has more room on a boss than the plan for
	// boss cancels assumed. PB_CyberdemonGK fires CyberBalls at Speed 20
	// against a parry_maxspeed of 56 - slower than an imp ball - and carries
	// six attacks with leads of 5 to 24 tics. PB_MastermindGK is the hitscan
	// case the assumption fits: a tracer on a 1-tic lead.
	//
	// +BOSS and countkill, with absurd health excluded - PB uses 99999 and
	// 1e12 as indestructible markers on things that are scenery, so health is
	// not a boss test but it is a usable NON-boss test. Classes something
	// replaces are skipped below.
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

			// WHAT SPAWNS, not what is declared. The stock Cyberdemon and
			// SpiderMastermind are both superseded here, and counting them
			// reported the two best-known bosses in the game as having no
			// attack the chain can name.
			//
			// GetReplacement is the engine's own answer (actor.zs:685), so
			// there is no map to keep in step with the load order; weapons.zs
			// uses the same idiom for "nothing supersedes me".
			if(Actor.GetReplacement(c) != c) continue;

			bosses++;

			// ASKED OF THE CHAIN, not walked.
			//
			// This used to sample the Missile and Melee labels 24 states
			// deep. PB uses 127 attack labels and PB_AnnihilatorGK's known
			// missile state is at index 32, so a fully covered boss answered
			// zero. Nothing at runtime can enumerate labels
			// (p_states.cpp:1136-1143), so a wider walk means a longer list
			// of another mod's names - and the chain already resolved every
			// row to a key when it loaded the table.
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

	// How much of this stack's arsenal the player has actually cancelled.
	//
	// A RUNTIME sweep, never a shipped table: the denominator is whatever is
	// loaded right now, so it cannot rot the way a hand-kept list of monster
	// names would. Same shape as BossCoverage above - walk the Missile and
	// Melee chains of every countkill monster, key each state, ask the chain
	// what it knows - except the denominator is every monster rather than
	// every boss, and it is deduped by KEY so two classes sharing an attack
	// count once.
	//
	// The numerator comes from Cancel_IntentChain.cancelledKeys, which the
	// controller writes at the moment a cancel lands. Session-scoped, so this
	// resets when the game does and is a record of a sitting rather than a
	// permanent checklist.
	//
	// Printed per map load alongside the other two, which is also the cadence
	// that makes it readable: the number only moves when you cancel something
	// you had not cancelled before.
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
				// FindStateByString, not FindState: a StateLabel resolves at
				// compile time, so a label chosen at runtime cannot be one.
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

		// Guarded: the sweep counts attacks the chain can currently name, and
		// a cancel may have landed on one it has since forgotten, so the
		// numerator can exceed the denominator. Reported honestly rather than
		// clamped into a tidy percentage that hides it.
		String pct = (total > 0)
					 ? String.Format("%.0f%%", 100.0 * got / total)
					 : "-";

		Console.Printf("\cjcancel mastery\c- cancelled %d of the %d attacks "
					   "this stack can offer (%s)%s",
					   got, total, pct,
					   got > total ? " \cg| more cancelled than the chain now "
								     "names - it has forgotten some\c-" : "");
	}

	// Does the cancel gate's allow-list still match this stack?
	//
	// The gate is the one place in the mod where a hit is REFUSED, so a drifted
	// class name here does not misbehave - it silently makes a whole route
	// uncancelable, which is invisible in play and the exact failure shape this
	// tree keeps hitting. The names come from arcade's measured list
	// (score.txt:826-882) and PB can rename them in any release.
	//
	// AllActorClasses rather than the gate itself: MeleeMove takes a live
	// inflictor, and a sweep has none. What it can prove is that the names
	// exist to be matched, which is the half that rots.
	// The fist names, one per index, because a `static const` array cannot be
	// read from inside a `static` function in ZScript - "Numeric type
	// expected" on FISTS.Size(). A switch is the documented way round it, and
	// it is the same shape arcade's own list-driven check had to take.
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

	play static void CancelRoutes()
	{
		// NOT named `fists`: ZScript matches identifiers case-insensitively, so
		// a local `fists` collides with a `FISTS` array - "Local variable FISTS
		// already defined", which is the same case-blind hazard that makes a
		// method called Case() unparseable in this tree.
		int kicks = 0, knives = 0, fistHits = 0;
		String missing = "";

		for(int i = 0; i < AllActorClasses.Size(); i++)
		{
			String cn = String.Format("%s", AllActorClasses[i].GetClassName());
			cn = cn.MakeLower();

			if(cn.IndexOf("kick") >= 0) kicks++;
			if(cn.IndexOf("knife") >= 0) knives++;
		}

		// Each name asked of the class list rather than of a Map, because the
		// question is whether PB still ships the name, so it asks the class list.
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

	// Does the gate answer what it is supposed to answer?
	//
	// Exists for the same reason arcade's MemoSelfCheck does, and it is the
	// same shape: the gate only runs when the player HITS something inside a
	// window, so no compile and no unattended map load ever exercises it. The
	// whole feature is a REFUSAL - it decides a hit was accidental - and a
	// refusal that is wrong looks exactly like a feature that is off.
	//
	// Damage types only, with a null inflictor: that exercises the groin route
	// and the plain kick, and - the case that matters most - proves an
	// ordinary bullet is REFUSED. The class-name half needs a live inflictor,
	// so the sweep above covers it by proving the names exist instead.
	play static void GateCheck()
	{
		int bad = 0;

		// The two routes, and the refusal.
		if(Cancel_Controller.MeleeMove('Kick', null) != Cancel_Controller.CANCEL_KICK)     bad++;
		if(Cancel_Controller.MeleeMove('LowKick', null) != Cancel_Controller.CANCEL_KICK)  bad++;
		if(Cancel_Controller.MeleeMove('Normal', null) != Cancel_Controller.CANCEL_NONE)   bad++;

		// 'Dick' must NOT read as a melee move - it is the groin route, and
		// conflating the two would make a low shot announce itself as a punch.
		if(Cancel_Controller.MeleeMove('Dick', null) != Cancel_Controller.CANCEL_NONE)     bad++;

		// PB's other zones are ordinary hits. A headshot is already its own
		// reward; making it cancel too would hand the gate back to gunfire.
		if(Cancel_Controller.MeleeMove('Head', null) != Cancel_Controller.CANCEL_NONE)     bad++;
		if(Cancel_Controller.MeleeMove('Leg', null) != Cancel_Controller.CANCEL_NONE)      bad++;

		// Now the gate itself, which is the classifier plus the cvars. Only
		// meaningful while both routes are on; with either off the refusals
		// below are that setting doing its job, so the check says which.
		String note = "";

		if(csh_cancel_deliberate && csh_cancel_on_groin && csh_cancel_on_melee)
		{
			if(Cancel_Controller.CancelRoute('Dick', null) != Cancel_Controller.CANCEL_GROIN) bad++;
			if(Cancel_Controller.CancelRoute('Kick', null) != Cancel_Controller.CANCEL_KICK)  bad++;

			// THE POINT OF THE WHOLE CHANGE: a rifle bullet landing inside an
			// open window earns nothing.
			if(Cancel_Controller.CancelRoute('Normal', null) != Cancel_Controller.CANCEL_NONE) bad++;
			if(Cancel_Controller.CancelRoute('Head', null) != Cancel_Controller.CANCEL_NONE)   bad++;

			// The low blow is the one route with a roll on it, so the gate is
			// the classifier, the cvars AND a threshold. CancelRoute above
			// still answers GROIN - the roll is applied after it, at the call
			// site - so what is checked here is the decision at its edges,
			// which is what a flipped comparison gets wrong.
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
		// Intent-chain key collisions, counted rather than reasoned about.
		//
		// KeyFor mixes class name index, sprite index and frame into 32 bits
		// (intent.txt). It used to bit-pack them, which could not fit - 16 bits
		// of class index, 13 of sprite, 5 of frame is 34 - so it masked the
		// sprite to 11 and aliased 275 of this stack's countkill monsters. A mix
		// has no ceiling to report, only collisions, so this counts those: every
		// state in every monster's attack chains, keyed, and the duplicates
		// tallied. A collision costs one attack the wrong countdown.
		//
		// FName indices are handed out per session in load order, which is also
		// why the learned table cannot be persisted to disk verbatim.
		// hash -> the first triple that produced it, as text. A repeat of the
		// SAME triple is not a collision - it is the same attack position, and
		// a chain is full of them (`POS1 GGGGGGGGGG 3` is one position ten
		// times). Only a different triple under the same hash is a real one, so
		// the triple is carried and compared rather than counted.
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
				// FindStateByString, not FindState: a StateLabel is resolved
				// at COMPILE time, so a label picked at runtime cannot be one
				// - `FindState(cond ? 'Missile' : 'Melee')` is "Cannot convert
				// Name to StateLabel". FindStateByString takes a real String
				// (actor.zs:823-824).
				State st = d.FindStateByString(which == 0 ? "Missile" : "Melee");

				for(int n = 0; n < 24 && st; n++, st = st.NextState)
				{
					int k = Cancel_IntentTracker.KeyForClass(c, st);
					if(k == 0) continue;

					keyed++;

					String triple = String.Format("%s:%d:%d",
												  c.GetClassName(), int(st.sprite),
												  st.Frame & 31);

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
