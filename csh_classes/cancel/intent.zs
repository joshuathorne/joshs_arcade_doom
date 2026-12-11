// Monster intent chain. Learns, per (class, state), the tics from that state to
// the monster's hit, by recording state transitions and back-dating each hit.
// The lead is measured because 81% of PB attack entries open on a zero-tic frame
// and State exposes no action function (tools/survey_pb_windup.py: 140 attacks,
// 116 classes; median windup 10 tics).
//
// Cost rules: never call State.DistanceTo (StaticFindStateOwner scans ~5000
// classes, p_states.cpp:100); never iterate monsters; work only on transitions.
// csh_intent_debug 1 prints cost and learned counts.
//
// `god` prevents learning: P_DamageMobj returns before WorldThingDamaged for
// CF_GODMODE (p_interaction.cpp:1318-1326). Test with `buddha`.

class Cancel_IntentTracker : Inventory
{
	const HIST = 8;          // transitions remembered; a windup is 3-8 states
	const MAX_LEAD = 45;     // longest measured windup is 40 tics

	private State hs[HIST];
	private int   ht[HIST];
	private int   hh;

	private State last;
	private Cancel_IntentChain chain;

	int intentTics;          // tics until the hit lands, counting down
	int intentKey;           // attack identity, stable per class per attack

	Default
	{
		Inventory.MaxAmount 1;
		+INVENTORY.UNDROPPABLE;
		+INVENTORY.UNTOSSABLE;
		+INVENTORY.QUIET;
	}

	// FNV-1a over class name index, sprite index, frame and duration; duration tells a windup from a
	// walk step that draws the same frame. csh_selftest counts collisions.
	static int KeyFor(Actor mo, State s)
	{
		return mo ? KeyForClass(mo.GetClass(), s) : 0;
	}

	// Takes a class so the diagnostics sweep can key the readonly default actor.
	static int KeyForClass(class<Actor> cls, State s)
	{
		if (!cls || !s)
			return 0;

		int h = 0x811C9DC5;

		h = (h ^ int(cls.GetClassName())) * 16777619;
		h = (h ^ int(s.sprite)) * 16777619;
		h = (h ^ (s.Frame & 31)) * 16777619;
		h = (h ^ s.Tics) * 16777619;

		// 0 is the "nothing known" sentinel.
		return h == 0 ? 1 : h;
	}

	override void DoEffect()
	{
		super.DoEffect();

		if (!owner || owner.health <= 0)
			return;

		State cur = owner.CurState;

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
			// Teach records every state of the run-up, so an unknown state means
			// the monster left the attack (pain, interrupt, death). End the countdown.
			intentTics = 0;
			intentKey = 0;
			Publish();
		}
	}

	// Published channel: Amount = tics until the hit. Readers must resolve this
	// class by name at runtime (FindOptionalInv, score.txt:487); a literal
	// FindInventory("Cancel_IntentTracker") binds at compile time and fails to
	// load without this mod. special1/special2 (damage, key) are not contractual.
	private void Publish()
	{
		Amount = intentTics;

		special1 = (chain && intentKey != 0) ? chain.DamageFor(intentKey) : 0;
		special2 = intentKey;
	}

	// Called when this monster lands a hit: each state in the last MAX_LEAD tics
	// is recorded at its distance from the hit.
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
			if (lead <= 0 || lead > MAX_LEAD)
				continue;

			int key = KeyFor(owner, hs[i]);
			if (!chain.Idle(owner.GetClass(), key))
				chain.Learn(key, lead, dmg);
		}
	}
}

// Static so learned leads survive map changes. Statics still receive world
// events (events.cpp:686, :1842).
class Cancel_IntentChain : StaticEventHandler
{
	// key -> tics from that state to the hit, and the hit's damage.
	private Map<int, int> leadTics;
	private Map<int, int> leadDamage;

	// key -> attack name from the table (state label or derived name). Table only:
	// the chain sees a State, never the label it was reached through.
	private Map<int, String> leadMove;

	// key -> dmg_max, the worst roll measured.
	private Map<int, int> leadMax;

	// Instrumentation, printed by csh_intent_debug.
	int transitions, lookups, learns, hits;

	// Offer filter counts: target dead or absent, or target is a non-player.
	int offers, offerNobody, offerInfight;

	private int nearest;
	private String nearestMove;		// name of the soonest attack

	// Monsters cancelable and aimed at a player this tic; reset each WorldTick.
	private int readyNow;
	private int lastReport, peakTrans, tickTrans;

	// Table load statistics for the debug readout.
	private bool tableLoaded;
	int tableRows, tableApplied, tableMissed, tableInert, tableForeign, tableIdle;
	int tableNamed;
	String sampleClass, sampleName;
	int tableDrift;

	// Load time in ms: class index sweep, and whole load.
	int tableSweepMS, tableMS;

	// Roster the table was measured on, and the loaded roster.
	int tableMons, tableKill, liveMons, liveKill;

	// Rows resolved by sprite identity, and by position.
	int tableByArt, tableByIndex;

	// Rows naming an attack that cannot hurt the player.
	int tableHarmless;

	// Bound on any NextState walk; NextState can cycle (`loop`, and DEHACKED
	// self-links, d_dehacked.cpp:585). The generator never emits past 160.
	const TABLE_MAXINDEX = 200;

	// Loaded here because sprite data is unset at OnRegister, where
	// ValidateSpriteFrame fails and Cancel_Art.FromState returns "".
	override void WorldLoaded(WorldEvent e)
	{
		LoadTable();
	}

	// The state in this label's chain drawing a given sprite frame, or null.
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

	// Keys of each class's See and Spawn frames, and the classes indexed.
	private Map<int, int>  idleKeys;
	private Map<Name, int> idleBuilt;

	// True for a frame the class also walks or stands on. A lead there would open a window on a
	// monster that is only walking.
	bool Idle(class<Actor> cls, int key)
	{
		Name cn = cls.GetClassName();

		if (!idleBuilt.CheckKey(cn))
		{
			idleBuilt.Insert(cn, 1);

			let d = GetDefaultByType(cls);

			for (int which = 0; which < 2; which++)
			{
				State st = (which == 0) ? d.SeeState : d.SpawnState;

				for (int n = 0; n < TABLE_MAXINDEX && st; n++, st = st.NextState)
					if (st.Tics != 0)
						idleKeys.Insert(Cancel_IntentTracker.KeyForClass(cls, st), 1);
			}
		}

		return idleKeys.CheckKey(key);
	}

	// Pre-seeds leads from the game's attack table (CSH_Game.AttackTable, generated by
	// Addons/CUSTOM/intent_sim).
	// Rows address class|label|index (FindStateByString, actor.zs:824) because the
	// class FName index changes per run; input is untrusted.
	private void LoadTable()
	{
		if (tableLoaded || !csh_intent_table)
			return;

		tableLoaded = true;

		uint t0 = MSTime();

		// Full-name lookup bypasses the 8-char shortName (texturemanager.cpp:244-250).
		int lump = Wads.CheckNumForFullName(CSH_Game.AttackTable());

		if (lump < 0)
			return;

		Array<String> lines;
		Wads.ReadLump(lump).Split(lines, "\n", TOK_SKIPEMPTY);

		// Name -> AllActorClasses index, built once.
		Map<Name, int> byName;

		for (int i = 0; i < AllActorClasses.Size(); i++)
		{
			let c = AllActorClasses[i];
			if (!c)
				continue;

			if (!byName.CheckKey(c.GetClassName()))
				byName.Insert(c.GetClassName(), i);

			// Live roster, compared against the table's `# roster` header.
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
				// `# roster|mons|countkill`: the stack the table was measured on.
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
				// Class absent from this stack.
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
				// Label gone: the pack changed since generation.
				tableMissed++;
				continue;
			}

			// Resolve by sprite name (f[9]) first; index is a position and shifts
			// when a state is inserted. 316 of 996 rows have no nameable sprite.
			State st = null;

			if (f.Size() > 9 && f[9] != "-")
			{
				st = FindByArt(entry, f[9]);

				if (!st)
				{
					// Sprite absent from the chain: the row is stale.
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

			// Lead 0 cannot be represented (countdown runs only while > 0);
			// over MAX_LEAD is a corrupt row that would hold a window open.
			int lead = f[3].ToInt();

			if (lead <= 0 || lead > Cancel_IntentTracker.MAX_LEAD)
			{
				tableInert++;
				continue;
			}

			int key = Cancel_IntentTracker.KeyForClass(cls, st);

			if (Idle(cls, key))
			{
				tableIdle++;
				continue;
			}

			Learn(key, lead, f[4].ToInt());

			// Resolved attacks per class.
			tableFor.Insert(cn, (tableFor.CheckKey(cn) ? tableFor.Get(cn) : 0)
								+ 1);

			// Optional columns: f[5] dmg_max, f[11] pfactor.
			// Older tables omit them.
			if (key != 0)
			{
				if (f.Size() > 5)
				{
					int mx = f[5].ToInt();
					if (mx > 0)
						leadMax.Insert(key, mx);
				}

				// "-" means a factor of 0; the generator writes a number otherwise.
				if (f.Size() > 11 && f[11] == "-")
					tableHarmless++;
			}

			// f[10] is the display name from intent_sim/names.py; the label is
			// the fallback for older tables.
			if (key != 0)
			{
				String mv = (f.Size() > 10 && f[10].Length() > 0) ? f[10] : f[1];
				if (mv.Length() > 0)
				{
					leadMove.Insert(key, mv);
					tableNamed++;

					// A sample name that differs from its label, for the readout.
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

		// Warn once when the table was measured on a different roster.
		if (csh_intent_debug && tableMons > 0 && tableMons != liveMons)
			Console.Printf("\cgcsh\c-: %s was measured on a stack "
						   "with %d monster classes (%d counted); this one has "
						   "%d (%d counted). Regenerate it with "
						   "Addons/CUSTOM/intent_sim.",
						   CSH_Game.AttackTable(), tableMons, tableKill, liveMons, liveKill);
	}

	override void WorldThingSpawned(WorldEvent e)
	{
		let mo = e.Thing;
		if (!mo || !mo.bISMONSTER || mo.bFRIENDLY)
			return;
		if (mo.FindInventory("Cancel_IntentTracker"))
			return;

		mo.GiveInventory("Cancel_IntentTracker", 1);
	}

	override void WorldThingDamaged(WorldEvent e)
	{
		// Populates Thing, Inflictor, DamageSource, Damage, DamageType
		// (events.cpp:1842-1856).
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

	// Collects the soonest hit aimed at a live player this tic; WorldTick
	// publishes it to csh_intent_tics.
	void Offer(Actor mo, int tics, String move = "")
	{
		if (tics <= 0)
			return;

		offers++;

		// `target` is checked at offer time so a monster that turned mid-swing
		// or is infighting is dropped.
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

		// Same condition under which Cancel_Controller holds a window open.
		// Measured 16-26 aimed monsters in a 133-monster fight.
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

		// Shortest lead wins; a state can be reached by more than one route.
		int known = leadTics.CheckKey(key) ? leadTics.Get(key) : -1;
		if (known < 0 || lead < known)
			leadTics.Insert(key, lead);

		leadDamage.Insert(key, dmg);
	}

	// Resolved table rows per class name; 0 for a class the table does not cover.
	private Map<Name, int> tableFor;

	int RowsFor(Name cls)
	{
		if (!tableLoaded)
			LoadTable();

		return tableFor.CheckKey(cls) ? tableFor.Get(cls) : 0;
	}

	int Lead(int key)
	{
		// Lazy: another mod's handler can ask before WorldLoaded runs here.
		if (!tableLoaded)
			LoadTable();

		lookups++;
		return leadTics.CheckKey(key) ? leadTics.Get(key) : -1;
	}

	// Attack keys the player has cancelled this session. Unarchived.
	private Map<int, int> cancelledKeys;

	// Counted on insert: Map.CountUsed returns uint, which ZScript will not narrow to int.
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

	// The next four omit `const`: Map.Get is not flagged readonly (maps.cpp:441,
	// codegen.cpp:9417-9424), and ZScript 5.0 rejects it on a const receiver.

	// "" when the table has no name for the key.
	String MoveFor(int key)
	{
		return leadMove.CheckKey(key) ? leadMove.Get(key) : "";
	}

	int DamageFor(int key)
	{
		return leadDamage.CheckKey(key) ? leadDamage.Get(key) : 0;
	}

	// Worst measured roll, or 0 when unknown.
	int MaxDamageFor(int key)
	{
		return leadMax.CheckKey(key) ? leadMax.Get(key) : 0;
	}

	// Class name -> whether it matches ignoreList, the csh_cancel_ignore it was built for.
	private Map<Name, int> ignoreMemo;
	private String ignoreList;

	private bool NameIgnored(Name cls)
	{
		if (ignoreList != csh_cancel_ignore)
		{
			ignoreList = csh_cancel_ignore;
			ignoreMemo.Clear();
		}

		if (ignoreMemo.CheckKey(cls)) return ignoreMemo.Get(cls) != 0;

		String cn = cls;
		cn = cn.MakeLower();

		Array<String> pats;
		ignoreList.MakeLower().Split(pats, ",", TOK_SKIPEMPTY);

		bool named = false;
		for (int i = 0; i < pats.Size() && !named; i++)
		{
			String pat = pats[i];
			pat.Replace(" ", "");
			named = pat.Length() > 0 && cn.IndexOf(pat) >= 0;
		}

		ignoreMemo.Insert(cls, named);
		return named;
	}

	// True when the class name matches a csh_cancel_ignore substring. +BOSS
	// monsters and attacks with max damage >= csh_cancel_heavy are never ignored
	// ("fodder" also matches CyberFodder).
	bool IsIgnored(Actor mo, int key)
	{
		if (!mo || mo.bBOSS || !NameIgnored(mo.GetClassName())) return false;

		int mx = MaxDamageFor(key);
		if (mx > 0 && mx >= csh_cancel_heavy) return false;

		return true;
	}

	// Published cvars, resolved once.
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

		// Name of the soonest attack; empty when the table has none.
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
		               "%d not in this stack, %d walk frames, %d drifted, %d harmless; %d by "
		               "sprite, %d by position) in %dms (%dms of it the "
		               "class index) | %d hits | transitions %d "
		               "(peak %d/tic) | lookups %d | learned %d | named %d "
		               "(%s: %s)",
		               level.maptime, known, tableApplied, tableRows, tableMissed,
		               tableInert, tableForeign, tableIdle, tableDrift, tableHarmless,
		               tableByArt, tableByIndex, tableMS, tableSweepMS,
		               hits, transitions, peakTrans, lookups, learns,
		               tableNamed,
		               sampleClass.Length() > 0 ? sampleClass : "-",
		               sampleName.Length() > 0 ? sampleName : "none derived");

		int kept = offers - offerNobody - offerInfight;
		Console.Printf("\cdintent\c- announcer: %d offers, %d kept (%d%%) | "
		               "dropped %d at nobody, %d infighting",
		               offers, kept,
		               offers > 0 ? (kept * 100) / offers : 0,
		               offerNobody, offerInfight);
	}
}
