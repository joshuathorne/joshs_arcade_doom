// The monster intent chain.
//
// A cancel needs to know that a monster is ABOUT to hit, and which attack it
// has chosen. Neither can be read off the state tables:
//
//   - 81% of attack entry points open on a zero-tic frame, 27% of them a
//     zero-tic A_Jump (tools/survey_pb_windup.py over PB Staging 11-1-26 and
//     the Oct-26 monster pack: 140 attacks, 116 classes). A detector that
//     waits for a held frame at the Melee or Missile label sees one attack in
//     five.
//   - ZScript's State exposes sprite, frame, tics and NextState, but NOT the
//     action function, so walking the chain can never find the frame that
//     deals the damage.
//
// But the windows are real - median 10 tics, 69% of attacks have 6 or more -
// so the problem is purely detection. This learns it by watching instead:
// record the states a monster passes through, and when it lands a hit, write
// down how far each of those states was from the hit. After that, a monster
// sitting in a known state IS an intent, with a countdown and an identity.
//
// The identity is the post-A_Jump state, so it names the attack the monster
// actually chose - the half no static analysis can reach, and the substrate
// for per-attack rules without a table of monster names.
//
// ------------------------------------------------------------------ cost
//
// Three rules, each forced by something measured in the engine:
//
//   1. NEVER call State.DistanceTo. It runs StaticFindStateOwner, a linear
//      scan over every actor class in the game (p_states.cpp:100) - about
//      5000 of them on this stack. The key here is built from the class name
//      index, the sprite index and the frame, all plain ints already in hand.
//   2. NEVER iterate monsters. The tracker is an item on the monster, ticked
//      by machinery that already runs, so the work is O(1) per monster and
//      there is no search anywhere.
//   3. Work on TRANSITION, not per tic. A state lasts several tics, so the
//      per-tic path is one pointer compare and one decrement.
//
// csh_intent_debug 1 prints what it costs and what it has learned.
//
// ------------------------------------------------------- testing this
//
// `god` makes the chain UNTEACHABLE. P_DamageMobj returns at
// p_interaction.cpp:1318-1326 for CF_GODMODE, before WorldThingDamaged is
// ever raised, so no hit is ever seen, nothing is learned, and every cancel
// window falls back to the state test - measured, 41 of 41 window openings
// read "via flag" across two sessions. Use `buddha`,
// which takes the damage and only refuses the death. Invulnerability spheres
// and +NODAMAGE have the same effect in real play, briefly.

class Cancel_IntentTracker : Inventory
{
	const HIST = 8;          // transitions remembered; a windup is 3-8 states
	const MAX_LEAD = 45;     // longest windup measured was 40 tics

	private State hs[HIST];
	private int   ht[HIST];
	private int   hh;

	private State last;
	private Cancel_IntentChain chain;

	// What this monster is about to do, if anything is known about it.
	int intentTics;          // tics until the hit lands, counting down
	int intentKey;           // which attack - stable per class per attack

	Default
	{
		Inventory.MaxAmount 1;
		+INVENTORY.UNDROPPABLE;
		+INVENTORY.UNTOSSABLE;
		+INVENTORY.QUIET;
	}

	// Class name index, sprite index and frame - three ints already in hand,
	// no engine search, which is rule 1 at the top of this file.
	//
	// A MIX, not a bit-pack. The pack this replaces needed 16 bits of class
	// index (measured max 48443), 13 of sprite (max 5022) and 5 of frame = 34
	// bits, which does not fit in an int - so it masked the sprite to 11 bits
	// and aliased the attack chains of 275 of this stack's 443 countkill
	// monsters. FNV-1a spreads all three across the whole 32 bits instead;
	// csh_debug_tallyart counts the collisions that are actually left.
	static int KeyFor(Actor mo, State s)
	{
		return mo ? KeyForClass(mo.GetClass(), s) : 0;
	}

	// Split out so the diagnostics sweep can key a class it has no instance
	// of - GetDefaultByType hands back a readonly Actor, which KeyFor above
	// cannot take.
	static int KeyForClass(class<Actor> cls, State s)
	{
		if (!cls || !s)
			return 0;

		int h = 0x811C9DC5;

		h = (h ^ int(cls.GetClassName())) * 16777619;
		h = (h ^ int(s.sprite)) * 16777619;
		h = (h ^ (s.Frame & 31)) * 16777619;

		// 0 is the "nothing known" sentinel everywhere else in this file.
		return h == 0 ? 1 : h;
	}

	override void DoEffect()
	{
		super.DoEffect();

		if (!owner || owner.health <= 0)
			return;

		State cur = owner.CurState;

		// The per-tic path. One compare, one decrement, and the window test -
		// which is only reached while a countdown is actually running.
		if (cur == last)
		{
			if (intentTics > 0)
			{
				intentTics--;
				Publish();

				if (chain && intentTics <= 35
					&& !chain.IsIgnored(owner, intentKey))
					chain.Offer(owner, intentTics, chain.MoveFor(intentKey));
			}
			return;
		}

		last = cur;

		if (!chain)
			chain = Cancel_IntentChain(StaticEventHandler.Find("Cancel_IntentChain"));
		if (!chain)
			return;

		hh = (hh + 1) % HIST;
		hs[hh] = cur;
		ht[hh] = level.maptime;

		chain.transitions++;

		int k = KeyFor(owner, cur);
		int lead = chain.Lead(k);

		if (lead >= 0)
		{
			intentKey = k;
			intentTics = lead;
			Publish();
		}
		else
		{
			// An unknown state ENDS the countdown - this is "the monster
			// changed its mind", and without it there was no such thing.
			//
			// Safe because Teach records every state in the run-up, all HIST
			// slots of it, so once an attack has landed once its whole chain
			// is known. An unknown state therefore means the monster left the
			// attack: flinched into Pain, got interrupted, died. The countdown
			// used to keep running through that, so the cancel window stayed
			// open - and IsPerfectWindow kept returning true - on a monster
			// that was no longer swinging at anything. PB monsters flinch
			// constantly, so this fired often.
			intentTics = 0;
			intentKey = 0;
			Publish();
		}
	}

	// The published channel. Any mod can read this monster's intent with no
	// compile-time dependency on anything here - but NOT by naming the class
	// inline. `FindInventory("Cancel_IntentTracker")` does not work: a string
	// literal in that position is converted to a class at COMPILE time, and
	// the reader is refused outright when this mod is absent -
	//   Unknown class name 'Cancel_IntentTracker' of type 'Inventory'
	// which is measured, not theorised. The class has to be resolved by name
	// at runtime first, the way FindOptionalInv does it (score.txt:487):
	//
	//     class<Inventory> tr;                        // resolved once
	//     for (int i = 0; i < AllClasses.Size(); i++)
	//         if (AllClasses[i].GetClassName() == 'Cancel_IntentTracker')
	//             tr = (class<Inventory>)(AllClasses[i]);
	//
	//     let t = mo.FindInventory(tr);               // then this
	//     int tics = t ? t.Amount : 0;                // no cast, no dependency
	//
	// `Amount` is a plain int on base Inventory, so the pointer FindInventory
	// returns is enough. Same pattern both repos already use across the
	// boundary (csh_intent_tics, Parry_Mark, Parry_Impact), per-monster
	// instead of one global scalar. Proven both ways with E:/tmp/intent_reader:
	// it loads and runs with this mod absent, and reads live countdowns with
	// it present.
	//
	// ONE value is the contract: tics until the hit. Damage and identity are
	// functions of (class, current state) and csh_attacks.txt is a public
	// lump, so a reader that wants them can resolve them itself rather than
	// depending on a wire format this would then owe it forever. special1 and
	// special2 are filled in as a convenience and are explicitly NOT
	// contractual - do not build on them.
	private void Publish()
	{
		Amount = intentTics;

		special1 = (chain && intentKey != 0) ? chain.DamageFor(intentKey) : 0;
		special2 = intentKey;
	}

	// Called when this monster lands a hit: every state it passed through in
	// the last MAX_LEAD tics is that far from a hit.
	void Teach(int atTic, int dmg)
	{
		if (!chain)
			chain = Cancel_IntentChain(StaticEventHandler.Find("Cancel_IntentChain"));
		if (!chain)
			return;

		for (int n = 0; n < HIST; n++)
		{
			int i = (hh - n + HIST * 2) % HIST;
			if (!hs[i])
				continue;

			int lead = atTic - ht[i];
			if (lead < 0 || lead > MAX_LEAD)
				continue;

			chain.Learn(KeyFor(owner, hs[i]), lead, dmg);
		}
	}
}

// StaticEventHandler, not EventHandler. A per-level handler is destroyed on
// unload, so everything this had learned went with it and every map began
// knowing nothing - measured, 70 seconds on MAP01 relearned only 8 attacks
// from 5 hits. That was tolerable while nothing depended on the chain and is
// fatal now that the cancel window does: cancels would be dead for the first
// minutes of every map.
//
// Statics still receive the world events this needs (events.cpp:686, :1842).
class Cancel_IntentChain : StaticEventHandler
{
	// key -> tics from that state to the hit, and what the hit was worth.
	private Map<int, int> leadTics;
	private Map<int, int> leadDamage;

	// key -> the state LABEL the attack lives under. PB's own vocabulary:
	// fireplasma, chargeloop, meleestart, missile3. That is the nearest thing
	// to a move name that exists anywhere - nothing in the state tables
	// carries one - and the attack table already addresses rows by it, so it
	// costs nothing to keep what was being thrown away after resolution.
	//
	// Table only. A move learned by being hit has no label, because the chain
	// sees a State and never the label it was reached through.
	private Map<int, String> leadMove;

	// The rest of what the measured table already knew and was throwing away
	// after resolution. All three are TABLE ONLY - an attack learned by being
	// hit has a lead and a damage figure and nothing else.
	//
	//   leadMax      dmg_max, the worst roll measured, not the median. "How
	//                bad can this one be" is the question a tell answers.
	//   leadType     the damage type PB used, for anything that wants to
	//                colour by element.
	//   leadHarmless pfactor was "-", meaning the player's own DamageFactor
	//                for that type is ZERO: the attack cannot hurt them at
	//                all. Worth knowing before warning someone about it.
	private Map<int, int>    leadMax;
	private Map<int, String> leadType;
	private Map<int, int>    leadHarmless;

	// Instrumentation. This is a new system on a hot path; it reports its own
	// cost rather than being assumed cheap.
	int transitions, lookups, learns, hits;

	// What the announcer threw away, and why. A monster in an attack
	// state is not necessarily attacking YOU: it may be infighting, or
	// swinging at a target that has already died. Both reach Offer.
	int offers, offerNobody, offerInfight;

	private int nearest;
	private String nearestMove;		// the name of that soonest attack

	// How many monsters are cancelable AND aimed at you, this tic. Accumulated
	// by Offer and reset with nearest, so it is a snapshot rather than a total.
	private int readyNow;
	private int lastReport, peakTrans, tickTrans;

	// What the pre-seeded table contributed, so the readout can say whether
	// the chain started the map knowing anything, and why not when it did not.
	private bool tableLoaded;
	int tableRows, tableApplied, tableMissed, tableInert, tableForeign;
	// Names loaded, and one example of one, so a readout can distinguish
	// "the table has names" from "the table has a name column full of
	// labels" - the two look identical in a row count.
	int tableNamed;
	String sampleClass, sampleName;
	int tableDrift;

	// This is a startup cost on somebody's machine, so it is measured rather
	// than assumed. tableSweepMS is the one-off AllActorClasses index; tableMS
	// is the whole load.
	int tableSweepMS, tableMS;

	// The roster the table was measured on, and the one actually loaded.
	int tableMons, tableKill, liveMons, liveKill;

	// How each applied row was addressed: by the drift-proof sprite identity,
	// or by position because the state has no nameable sprite.
	int tableByArt, tableByIndex;

	// How many rows name an attack that cannot hurt the player at all.
	// Reported, because "the suppression is on and nothing is suppressed"
	// and "the column is missing" look identical from the outside.
	int tableHarmless;

	// Longest chain walk a table row may ask for. NextState can CYCLE - a
	// `loop` points it back, and DEHACKED writes `state->NextState = state`
	// outright (d_dehacked.cpp:585) - so an index read out of a file is an
	// unbounded loop waiting to happen. The generator never emits past 160.
	const TABLE_MAXINDEX = 200;

	// NOT at OnRegister, which is too early: sprite data is not set up yet, so
	// State.ValidateSpriteFrame() fails for every state and
	// CSH_TallyArt.FromState hands back "". Measured - the drift check had
	// 352 rows to verify and reported 352 of them unnameable, meaning it
	// could never fire. Everything else about the load worked there, which is
	// exactly why it went unnoticed: nothing else in it touches a texture.
	//
	// WorldLoaded is the first point where the sprite tables are real, and
	// there is nothing to read before a level exists anyway.
	override void WorldLoaded(WorldEvent e)
	{
		LoadTable();
	}

	// The state in this label's chain drawing a given sprite frame, or null.
	//
	// Bounded by TABLE_MAXINDEX for the same reason the index walk is:
	// NextState can cycle, so an unbounded search over a `loop` never ends.
	private State FindByArt(State entry, String want) const
	{
		State st = entry;
		String w = want.MakeUpper();

		for (int n = 0; n < TABLE_MAXINDEX && st; n++)
		{
			String art = Cancel_Art.FromState(st);

			if (art.Length() > 0 && art.MakeUpper() == w)
				return st;

			st = st.NextState;
		}

		return null;
	}

	// Pre-seed from the measured attack table, so the first cancel of a
	// session is as good as the hundredth. Generated by
	// Addons/CUSTOM/intent_sim; learning by being hit stays as the fallback
	// for anything the table does not cover.
	//
	// Rows address a state as class|label|index and never by key, because
	// KeyForClass hashes the class-name FName index, which the engine assigns
	// at load: the same monster's same sprite and frame keyed 895463825 in one
	// run and -652130959 in the next. A label survives a restart -
	// FindStateByString (actor.zs:824) plus NextState - so the key is computed
	// here, from the real State.
	//
	// Nothing in the file is trusted: it is external input, exactly like a
	// cvar a console can set to anything.
	private void LoadTable()
	{
		if (tableLoaded || !csh_intent_table)
			return;

		tableLoaded = true;

		uint t0 = MSTime();

		// Full name, not a bare lump name: the engine stores an 8-char
		// shortName per entry, and CheckNumForFullName is the lookup that
		// bypasses it (texturemanager.cpp:244-250).
		int lump = Wads.CheckNumForFullName("csh_attacks.txt");

		if (lump < 0)
			return;

		Array<String> lines;
		Wads.ReadLump(lump).Split(lines, "\n", TOK_SKIPEMPTY);

		// Name -> AllActorClasses index, once. The alternative is a linear
		// scan over every class in the game per row.
		Map<Name, int> byName;

		for (int i = 0; i < AllActorClasses.Size(); i++)
		{
			let c = AllActorClasses[i];
			if (!c)
				continue;

			if (!byName.CheckKey(c.GetClassName()))
				byName.Insert(c.GetClassName(), i);

			// The live roster, counted in the sweep that was happening
			// anyway, so the table's own fingerprint can be checked against
			// it for nothing.
			let d = GetDefaultByType(c);
			if (d && d.bISMONSTER)
			{
				liveMons++;
				if (d.bCOUNTKILL)
					liveKill++;
			}
		}

		tableSweepMS = MSTime() - t0;

		for (int i = 0; i < lines.Size(); i++)
		{
			if (lines[i].Left(1) == "#")
			{
				// `# roster|mons|countkill` records the stack the table was
				// measured on. A different count is not fatal - the rows that
				// resolve are still right - but it is the difference between
				// a thin table and a wrong one, and it was invisible before.
				Array<String> h;
				lines[i].Split(h, "|", TOK_SKIPEMPTY);

				if (h.Size() > 2 && h[0] == "# roster")
				{
					tableMons = h[1].ToInt();
					tableKill = h[2].ToInt();
				}

				continue;
			}

			Array<String> f;
			lines[i].Split(f, "|", TOK_SKIPEMPTY);

			// class|label|index|lead|damage|...
			if (f.Size() < 5)
				continue;

			tableRows++;

			Name cn = f[0];

			if (!byName.CheckKey(cn))
			{
				// A monster this stack does not have. Counted separately from
				// a resolution failure: "the table was built for a different
				// roster" and "the label moved under us" want different
				// answers, and one number for both says neither.
				tableForeign++;
				continue;
			}

			class<Actor> cls = AllActorClasses[byName.Get(cn)];
			let def = GetDefaultByType(cls);

			if (!def)
			{
				tableMissed++;
				continue;
			}

			State entry = def.FindStateByString(f[1]);

			if (!entry)
			{
				// The label is gone - the pack has changed since the table
				// was generated. Counted, because a table silently
				// addressing nothing is the failure mode worth seeing.
				tableMissed++;
				continue;
			}

			// SPRITE FIRST, position only as a fallback.
			//
			// `index` is a POSITION, so a pack revision that inserts one state
			// shifts every row after it onto the wrong state, silently. The
			// sprite's texture name is not a position - and it is exactly what
			// KeyForClass hashes, along with the class and the frame - so
			// searching the label's chain for it addresses the same state the
			// measurement was taken on no matter what moved. The row's `index`
			// stays in the file for the states that have no nameable sprite,
			// which is 316 of 996 on the current table: an invisible dispatch
			// frame has no art to match.
			State st = null;

			if (f.Size() > 9 && f[9] != "-")
			{
				st = FindByArt(entry, f[9]);

				if (!st)
				{
					// Declared a sprite that is nowhere in this label's
					// chain. The row is stale, and guessing a position
					// instead would aim it at whatever now sits there.
					tableDrift++;
					continue;
				}

				tableByArt++;
			}
			else
			{
				st = entry;

				int want = clamp(f[2].ToInt(), 0, TABLE_MAXINDEX);

				for (int n = 0; n < want && st; n++)
					st = st.NextState;

				if (!st)
				{
					tableMissed++;
					continue;
				}

				tableByIndex++;
			}

			// A lead of 0 is the tic the blow lands on: real, measured, and
			// unrepresentable, because DoEffect only counts down while
			// intentTics > 0 and IntentTics() reads anything <= 0 as unknown.
			// Over MAX_LEAD is a corrupt or stale row, and letting one in
			// would hold a cancel window open for as long as it claimed.
			int lead = f[3].ToInt();

			if (lead <= 0 || lead > Cancel_IntentTracker.MAX_LEAD)
			{
				tableInert++;
				continue;
			}

			int key = Cancel_IntentTracker.KeyForClass(cls, st);

			Learn(key, lead, f[4].ToInt());

			// HOW MANY ATTACKS THIS CLASS HAS IN THE TABLE.
			//
			// Counted here, where a row has already resolved to a real State
			// and a real key, so it answers "attacks the chain can act on"
			// rather than "rows that mention the name".
			tableFor.Insert(cn, (tableFor.CheckKey(cn) ? tableFor.Get(cn) : 0)
								+ 1);

			// Columns past the ones Learn takes:
			//   f[5]  dmg_max   f[7]  damagetype   f[11] pfactor
			// Guarded on Size() because a table generated before a column
			// existed is still a valid table - the row just says less.
			if (key != 0)
			{
				if (f.Size() > 5)
				{
					int mx = f[5].ToInt();
					if (mx > 0)
						leadMax.Insert(key, mx);
				}

				if (f.Size() > 7 && f[7] != "-" && f[7] != "None")
					leadType.Insert(key, f[7]);

				// "-" is the factor being 0, not a missing value: the
				// generator writes a real number otherwise.
				if (f.Size() > 11 && f[11] == "-")
				{
					leadHarmless.Insert(key, 1);
					tableHarmless++;
				}
			}

			// Field 10 is the presentable name, derived offline by
			// intent_sim/names.py from the projectile class the attack
			// actually spawned ("Hellion Ball", "Vile Freezer"), falling back
			// to the damage type and then to the label. The raw label is the
			// fallback here too, for a table generated before the column
			// existed - a state label is a poor name but it is a name, and
			// "Missile1Continue" on screen beats nothing on screen.
			//
			// Kept whether or not Learn took the lead: a shorter lead may
			// already be known from play, but the name is still the name.
			if (key != 0)
			{
				String mv = (f.Size() > 10 && f[10].Length() > 0) ? f[10] : f[1];
				if (mv.Length() > 0)
				{
					leadMove.Insert(key, mv);
					tableNamed++;

					// Kept for the readout: a name that is NOT just the
					// label proves the derived column arrived.
					if (sampleName.Length() == 0 && mv != f[1])
					{
						sampleClass = f[0];
						sampleName = mv;
					}
				}
			}

			tableApplied++;
		}

		tableMS = MSTime() - t0;

		// Loud, once, when the table was not measured on this stack. Not an
		// error: the rows that resolve are still correct. But "thin because
		// your pack is different" and "thin because something broke" are
		// different problems and used to look identical.
		if (tableMons > 0 && tableMons != liveMons)
			Console.Printf("\cgcsh\c-: csh_attacks.txt was measured on a stack "
						   "with %d monster classes (%d counted); this one has "
						   "%d (%d counted). Regenerate it with "
						   "Addons/CUSTOM/intent_sim.",
						   tableMons, tableKill, liveMons, liveKill);
	}

	override void WorldThingSpawned(WorldEvent e)
	{
		// One item per monster, at spawn. No iteration anywhere in this file.
		let mo = e.Thing;
		if (!mo || !mo.bISMONSTER || mo.bFRIENDLY)
			return;
		if (mo.FindInventory("Cancel_IntentTracker"))
			return;

		mo.GiveInventory("Cancel_IntentTracker", 1);
	}

	override void WorldThingDamaged(WorldEvent e)
	{
		// Unlike WorldThingDied, this event populates Thing, Inflictor,
		// DamageSource, Damage and DamageType (events.cpp:1842-1856).
		if (!e.Thing || !(e.Thing is "PlayerPawn"))
			return;

		let src = e.DamageSource;
		if (!src || !src.bISMONSTER)
			return;

		let tr = Cancel_IntentTracker(src.FindInventory("Cancel_IntentTracker"));
		if (!tr)
			return;

		hits++;
		tr.Teach(level.maptime, e.Damage);
	}

	// Published for other mods the way the parry mod publishes parry_tracked:
	// through a cvar, which costs no dependency in either direction and is
	// simply null when this mod is absent. The soonest hit any tracked monster
	// expects to land, in tics.
	void Offer(Actor mo, int tics, String move = "")
	{
		if (tics <= 0)
			return;

		offers++;

		// An attack is only worth announcing if it is coming at a player.
		//
		// This channel used to take every windup any tracked monster had
		// running, anywhere on the map. That is not what the telegraph means
		// - it reads "what is about to hit you" - and PB monsters spend much
		// of a fight infighting or swinging at something already dead, so the
		// global minimum was usually somebody else's problem. Noisy, and
		// rarely about the player.
		//
		// `target` is the enemy a monster is currently acting against: A_Look
		// sets it, A_Chase chases it, and infighting retargets it. Checking it
		// at the moment of the offer rather than at the start of the windup
		// also catches a monster that turned mid-swing.
		let t = mo ? mo.target : null;

		if (!t || t.health <= 0)
		{
			offerNobody++;
			return;
		}

		if (!t.player)
		{
			offerInfight++;
			return;
		}

		// The ROOM statement, which is the only shape of cancel readout that
		// survived. Counted here because this is already the one place that
		// knows an attack is (a) tracked, (b) not in an ignored family and
		// (c) aimed at a live player - which is exactly the condition under
		// which Cancel_Controller holds a window open. A second count
		// elsewhere would be the same decision made twice.
		//
		// A COUNT, which is the one shape that survives a crowd: measured 16-26
		// monsters aimed at the player in a 133-monster fight, and naming any of
		// them is the per-monster failure again with extra steps.
		readyNow++;

		if (nearest == 0 || tics < nearest)
		{
			nearest = tics;
			nearestMove = move;
		}
	}

	void Learn(int key, int lead, int dmg)
	{
		if (key == 0)
			return;

		learns++;

		// Keep the SHORTEST lead seen for a state. A state can be reached by
		// more than one route, and the tightest one is the honest window.
		int known = leadTics.CheckKey(key) ? leadTics.Get(key) : -1;
		if (known < 0 || lead < known)
			leadTics.Insert(key, lead);

		// Latest, not shortest: this is "what does this attack hit for", and
		// the last roll is as good an answer as the first.
		leadDamage.Insert(key, dmg);
	}

	// Table rows that resolved for a class, by name. Zero for a monster the
	// table does not cover - which is a different thing from a monster with
	// no attacks, and the reason this is counted rather than inferred.
	private Map<Name, int> tableFor;

	int RowsFor(Name cls)
	{
		if (!tableLoaded)
			LoadTable();

		return tableFor.CheckKey(cls) ? tableFor.Get(cls) : 0;
	}

	int Lead(int key)
	{
		// Lazy, because handler registration order across mods is not
		// guaranteed and a consumer can ask before WorldLoaded has run here.
		if (!tableLoaded)
			LoadTable();

		lookups++;
		return leadTics.CheckKey(key) ? leadTics.Get(key) : -1;
	}

	// ------------------------------------------------------------- mastery
	// Which attacks the player has actually COUNTERED, this session.
	//
	// On the chain rather than on a monster because it has to outlive both:
	// this is a property of the player's play, not of any one imp, and a
	// StaticEventHandler is the only thing here that survives a map change.
	// Deliberately NOT archived - "attacks I have cancelled" is a record of a
	// session, and persisting it would quietly turn it into a completionist
	// checklist nobody asked for.
	private Map<int, int> cancelledKeys;

	// Counted on insert rather than read back from the Map. CountUsed returns
	// uint and ZScript will not narrow that to int even with an explicit cast
	// - "Return type SInt4 mismatch with UInt4" - and every other count in
	// this file is an int.
	private int cancelledN;

	void NoteCancelled(int key)
	{
		if (key == 0 || cancelledKeys.CheckKey(key))
			return;

		cancelledKeys.Insert(key, 1);
		cancelledN++;
	}

	int CancelledCount() const
	{
		return cancelledN;
	}

	// THESE FOUR READ A MAP AND SO CANNOT BE `const`.
	//
	// A readonly struct may only call methods the engine flagged readonly
	// (codegen.cpp:9417-9424), and `Map.Get` carries no such flag - its native
	// registration sets none (maps.cpp:441). `const` here therefore makes the
	// receiver readonly and the Get illegal: four times, as
	// `Readonly struct on left hand side of Get not allowed`.
	//
	// ZScript 4.14 let it pass and 5.0 does not, so this is the whole reason
	// the bundle could not raise its language level. Every caller reaches
	// these through a plain `chain` reference and none needs a const receiver,
	// so dropping the qualifier costs nothing. They remain pure reads.

	// "" when unknown, which is most of them until the table covers the
	// roster - a caller must be able to tell "no name" from a name.
	String MoveFor(int key)
	{
		return leadMove.CheckKey(key) ? leadMove.Get(key) : "";
	}

	int DamageFor(int key)
	{
		return leadDamage.CheckKey(key) ? leadDamage.Get(key) : 0;
	}

	// The worst roll measured for this attack, or 0 when unknown. NOT the
	// median: a tell is about the ceiling.
	int MaxDamageFor(int key)
	{
		return leadMax.CheckKey(key) ? leadMax.Get(key) : 0;
	}

	// PB's damage type for this attack, or "" when unknown. Published for
	// anything that wants to colour a tell by element - the mapping itself is
	// deliberately not chosen here, because which colour reads is the one
	// question measurement cannot answer.
	String TypeFor(int key)
	{
		return leadType.CheckKey(key) ? leadType.Get(key) : "";
	}

	// True only when the table positively says the player's DamageFactor for
	// this attack is zero. Unknown is NOT harmless - an attack nothing is
	// known about must be assumed to hurt.
	bool HarmlessFor(int key) const
	{
		return leadHarmless.CheckKey(key);
	}

	// Is this monster in a family the player has removed from the system?
	//
	// Substring on the class name rather than a damage threshold: the thing
	// that reads as noise is a FAMILY - the risers that keep climbing out of
	// corpses - not every weak attack. A threshold silenced a third of the
	// corpus and took the dying-flail variants and the scientists with it.
	//
	// Two rails, because a substring is blunt. The obvious word to reach for
	// is "fodder", which PB uses for this family's own file - and which also
	// matches CyberFodder, a powerful enemy in this stack. So:
	//
	//   * +BOSS is never cancel-less, whatever it is called
	//   * an attack at or above csh_cancel_heavy stays cancellable, so the
	//     dangerous half of a matched monster's kit is still worth beating
	bool IsIgnored(Actor mo, int key) const
	{
		if (!mo) return false;

		String list = csh_cancel_ignore;
		if (list.Length() == 0) return false;

		String cn = mo.GetClassName();
		cn = cn.MakeLower();

		Array<String> pats;
		list.MakeLower().Split(pats, ",", TOK_SKIPEMPTY);

		bool named = false;
		for (int i = 0; i < pats.Size(); i++)
		{
			String pat = pats[i];
			pat.Replace(" ", "");
			if (pat.Length() > 0 && cn.IndexOf(pat) >= 0) { named = true; break; }
		}

		if (!named) return false;

		if (mo.bBOSS) return false;

		int mx = MaxDamageFor(key);
		if (mx > 0 && mx >= csh_cancel_heavy) return false;

		return true;
	}

	// Resolved once. These were looked up by name every tic; a cvar is
	// registered at load and never appears later, so the lookup can only ever
	// return the same pointer.
	private CVar pubTics, pubMove, pubReady;
	private bool pubResolved;

	override void WorldTick()
	{
		if (!pubResolved)
		{
			pubResolved = true;
			pubTics = CVar.FindCVar('csh_intent_tics');
			pubMove = CVar.FindCVar('csh_intent_move');
			pubReady = CVar.FindCVar('csh_cancel_ready');
		}

		if (pubTics)
			pubTics.SetInt(nearest);

		if (pubReady)
			pubReady.SetInt(readyNow);

		// The name of that same attack, published beside its countdown so a
		// reader gets both from one tic's snapshot. Empty when the soonest
		// attack is one the table does not name - which is honest, and is why
		// a consumer must branch on empty rather than printing nothing.
		if (pubMove)
			pubMove.SetString(nearestMove);

		nearest = 0;
		nearestMove = "";
		readyNow = 0;

		if (!csh_intent_debug)
			return;

		int t = transitions - tickTrans;
		tickTrans = transitions;
		if (t > peakTrans)
			peakTrans = t;

		if (level.maptime - lastReport < 350)
			return;

		lastReport = level.maptime;

		int known = 0;
		MapIterator<int, int> it;
		it.Init(leadTics);
		while (it.Next())
			known++;

		Console.Printf("\cdintent\c- t%d: %d attacks known (all maps), %d of them "
		               "pre-seeded from %d table rows (%d unresolved, %d inert, "
		               "%d not in this stack, %d drifted, %d harmless; %d by "
		               "sprite, %d by position) in %dms (%dms of it the "
		               "class index) | %d hits | transitions %d "
		               "(peak %d/tic) | lookups %d | learned %d | named %d "
		               "(%s: %s)",
		               level.maptime, known, tableApplied, tableRows, tableMissed,
		               tableInert, tableForeign, tableDrift, tableHarmless,
		               tableByArt, tableByIndex, tableMS, tableSweepMS,
		               hits, transitions, peakTrans, lookups, learns,
		               tableNamed,
		               sampleClass.Length() > 0 ? sampleClass : "-",
		               sampleName.Length() > 0 ? sampleName : "none derived");

		// The announcer's own filter, reported separately because "how much of
		// this was ever about the player" is the question it exists to answer.
		int kept = offers - offerNobody - offerInfight;
		Console.Printf("\cdintent\c- announcer: %d offers, %d kept (%d%%) | "
		               "dropped %d at nobody, %d infighting",
		               offers, kept,
		               offers > 0 ? (kept * 100) / offers : 0,
		               offerNobody, offerInfight);
	}
}
