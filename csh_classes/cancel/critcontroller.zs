class Cancel_Controller : inventory
{
	int stunTime;
	int maxTime;

	int windowOpened;	// owner age when the attack window opened
	State lastState;	// for spotting the tic an attack begins
	bool wasAttacking;	// previous tic's MF_JUSTATTACKED, for the same
	State missileEntry;	// first frame under Missile: that holds for a tic
	State meleeEntry;	// and the same under Melee:
	bool entriesResolved;
	bool inAction;
	bool canStun;
	bool isStunned;

	// True while the window is being driven by the intent chain rather than by
	// the state test below it. Kept so the fallback can be torn down cleanly
	// when an attack the chain knows about ends.
	bool intentWindow;

	// Owner age a parry grant runs to, 0 for none. See OpenFromParry.
	//
	// Not a third window source: the grant writes the FALLBACK window's own
	// fields, so expiry, the light, the PERFECT band and PublishVerdict need
	// no new branch. This int exists only so the intent teardown can tell a
	// live grant from a stale maxTime.
	int parryUntil;

	// Arcade Doom's anti-double-dip token, looked up at runtime so that naming
	// it is not a hard link. Cached per call site rather than per tic: the
	// class either exists for the whole session or never does.
	private static bool ArcadeAlreadyScaled(Actor who)
	{
		if (!who)
			return false;

		Name n = 'csh_JustAttacked';
		let c = (class<Inventory>)(n);
		return c && who.CountInv(c) > 0;
	}

	// ------------------------------------------------------- the cancel routes
	//
	// A cancel has to be something the player DID. Any damage landing inside a
	// window used to cancel the attack, which made the whole mechanic luck:
	// measured live, 3-6 monsters are cancelable at any instant out of 13
	// alive, so sustained fire cancels constantly by accident and the player
	// never learns what they did. Two deliberate routes replace it.
	//
	// Both are read off the damage event itself rather than from a trigger
	// window, because PB's own data answers the question exactly:
	//
	//   GROIN   PB picks the zone from the monster's OWN authored hitbox
	//           (posDickHB) and REPLACES the damage type with "Dick"
	//           (MathNMixins.zsc:494-500). Only PB_Projectile calls
	//           GetLimbDamage, so this arrives on bullet weapons alone - which
	//           makes it exactly the RANGED route: aim low on purpose.
	//   MELEE   PB gives its melee moves their own actors and types. You have
	//           to close on something that is about to hit you, and being late
	//           means wearing the attack - the same commitment, range and
	//           triggers as a parry, so the two mechanics become one grammar.
	//
	// Strings and names only. A PB class named here resolves at compile time and
	// would stop this mod loading without PB.
	enum Cancel_Move
	{
		CANCEL_NONE = 0,
		CANCEL_KICK,
		CANCEL_PUNCH,
		CANCEL_KNIFE,
		CANCEL_GROIN,
	}

	// Which melee move dealt this hit, or CANCEL_NONE.
	//
	// The allow-list is arcade's, measured against the four pk3s actually
	// loaded rather than reasoned about (score.txt:826-882), and copied rather
	// than called for the same reason Cancel_Art.FromState was: a static call
	// into the other mod is the dependency the split exists to remove.
	//
	// BOTH shortcuts fail, which is why this is a list:
	//
	//  - the damage type alone misses four kicks. SuperKickAttack,
	//    SuperAirKickAttack, DropKickAttack and SuperDropKickAttack all carry
	//    'ExtremePunches' (MELEE.dec:1570), which 646 monster Death./Pain.
	//    states carry too, so that type identifies nothing on its own.
	//  - the class name alone misses the ordinary kick, whose own name is the
	//    only thing that identifies it, and swallows MeleeStrikeSuperRound
	//    (MELEE.dec:1822) - a roundhouse KICK whose name says MeleeStrike.
	//
	// So: the type for the plain kick, a "kick" substring for its variants, and
	// an explicit name list for the fists. MeleeStrikeSuperRound is listed as a
	// kick because that is what it is.
	clearscope static int MeleeMove(Name damageType, Actor inflictor)
	{
		String dt = String.Format("%s", damageType);
		dt = dt.MakeLower();

		// Lowercased because PB names damage types inconsistently between
		// DECORATE and ZScript - the same reason Parry_Elements does it.
		if(dt == "kick" || dt == "lowkick")
			return CANCEL_KICK;

		if(!inflictor)
			return CANCEL_NONE;

		String cn = String.Format("%s", inflictor.GetClassName());
		cn = cn.MakeLower();

		if(cn.IndexOf("kick") >= 0 || cn == "meleestrikesuperround")
			return CANCEL_KICK;

		if(cn.IndexOf("knife") >= 0)
			return CANCEL_KNIFE;

		switch(inflictor.GetClassName())
		{
			case 'MeleeStrike1':
			case 'MeleeStrike2':
			case 'MeleeStrike1Smash':
			case 'MeleeStrike2Smash':
			case 'MeleeStrikeSuperHook':
			case 'BloodPunchPuff':
			case 'BPImpactPuff':
				return CANCEL_PUNCH;
		}

		return CANCEL_NONE;
	}

	// Which route, if any, earns this hit a cancel. CANCEL_NONE means the hit
	// landed inside the window by accident and must not cancel anything.
	clearscope static int CancelRoute(Name damageType, Actor inflictor)
	{
		if(!csh_cancel_deliberate)
			return CANCEL_KICK;		// the old behaviour: any hit cancels

		if(csh_cancel_on_groin && damageType == 'Dick')
			return CANCEL_GROIN;

		if(csh_cancel_on_melee)
		{
			int m = MeleeMove(damageType, inflictor);
			if(m != CANCEL_NONE)
				return m;
		}

		return CANCEL_NONE;
	}

	// Does a low blow of this roll land? Split from the roll itself so the
	// self-test can check the boundary without consuming the gameplay RNG,
	// which stays at the call site in play scope.
	clearscope static bool GroinTakes(int roll)
	{
		return roll <= clamp(csh_cancel_groin_chance, 0, 100);
	}

	clearscope static String RouteName(int route)
	{
		switch(route)
		{
			case CANCEL_KICK:  return "KICK";
			case CANCEL_PUNCH: return "PUNCH";
			case CANCEL_KNIFE: return "KNIFE";
			case CANCEL_GROIN: return "LOW BLOW";
		}
		return "";
	}

	override void ModifyDamage(int damage, Name damageType, out int newdamage, bool passive, Actor inflictor, Actor source, int flags)
	{
		if(passive && isStunned)
		{
			double a;
			a = max(1, ApplyDamageFactors(GetClass(), damageType, damage, int(damage * csh_critical_factor_r)));

			// csh_JustAttacked is ARCADE's "already multiplied this hit" token,
			// given on its headshot and backstab paths. Reading it keeps a
			// headshot and a stun from both multiplying one hit - but a string
			// literal here resolves the class at COMPILE time, which would
			// refuse to load this mod whenever arcade is absent. Resolved by
			// name instead: no arcade, no class, no dedupe needed, and the
			// stun multiplies normally.
			if(owner.CountInv("Cancel_JustStunned")
			   || (csh_critical_dontmultiply && ArcadeAlreadyScaled(owner)))
				a = damage;

			newDamage = int(a);
		}

		// ------------------------------------------------- the cancel lands
		//
		// Moved out of Arcade Doom's csh_Brain: the system that owns the
		// window owns the moment it closes. Arcade now only reads the verdict
		// and scores it, so it no longer has to do anything during a hit.
		//
		// Safe to write newdamage from both mods. GetModifiedDamage passes
		// `&damage` as the out parameter (p_mobj.cpp:7657), so it is an alias
		// for the RUNNING value: not writing leaves it alone, writing feeds
		// the next item, and two multipliers compose in either order.
		int route = CANCEL_NONE;

		if(passive && !isStunned && canStun && damage > 0
		   && csh_critical_enabled && source && source.player)
			route = CancelRoute(damageType, inflictor);

		// THE LOW BLOW IS A ROLL, and it is rolled HERE rather than inside
		// CancelRoute because that one is `clearscope static` - the self-test
		// calls it to check the routing, and a clearscope function that
		// consumed the gameplay RNG would both desync a netgame and make the
		// test depend on the roll. This is play scope, once per qualifying
		// hit.
		if(route == CANCEL_GROIN && !GroinTakes(random[CshGroin](1, 100)))
		{
			route = CANCEL_NONE;

			if(csh_debug_crits)
				Console.Printf("csh cancel: low blow on %s did not take"
							   " (%d%%)", owner.GetClassName(),
							   clamp(csh_cancel_groin_chance, 0, 100));
		}

		// Why the readout is here and not behind csh_debug_crits alone: this is
		// the branch that decides a hit was accidental, and "the cancel stopped
		// working" and "you stopped kicking" are the two things it has to tell
		// apart.
		if(csh_debug_crits && route == CANCEL_NONE && passive && canStun
		   && damage > 0 && source && source.player && csh_cancel_deliberate)
			Console.Printf("csh cancel: %s was open, hit by %s/%s - no route",
						   owner.GetClassName(), damageType,
						   inflictor ? inflictor.GetClassName() : 'none');

		if(route != CANCEL_NONE)
		{
			if(csh_critical_anticheese)
				owner.GiveInventory("Cancel_CritDelay", 1);

			if(owner.CountInv("Cancel_CritDelay") <= 2)
			{
				bool perfect = csh_perfect_enabled && IsPerfectWindow();

				// This mod's own scaling, mild by default. Arcade's
				// csh_cancel_amp augments it rather than replacing it.
				double f = csh_critical_factor;
				if(perfect) f *= csh_perfect_bonus;

				newdamage = max(1, int(damage * f));

				// Must come BEFORE initStun: IntentMove() needs
				// intentTics > 0 and the stagger zeros the countdown, so
				// after the stun there is nothing left to read. The same
				// ordering PublishVerdict depends on for args[1] (:735) -
				// that one gets it structurally by publishing a tic early,
				// which a string cvar cannot do per-monster, so this writes
				// at the moment instead.
				OnCancelLanded();
				PublishRoute(route);

				// The VERDICT sound, and the distinction matters: this fires
				// at the moment a cancel lands, so it confirms rather than
				// warns. Every telegraph in this mod was removed for speaking
				// BEFORE the event about one monster in a crowd; a sound on an
				// event that already happened has no such problem - there is
				// exactly one of them, and the player's attention is already
				// on what they just hit.
				//
				// On the owner, so the engine attenuates it by distance: a
				// cancel across the room arrives quieter than one in your
				// face, which is information. CHAN_7 is the slot the removed
				// telegraph used, so nothing else contends for it.
				if(csh_cancel_vol > 0)
					owner.A_StartSound(perfect ? "cancel/perfect"
											   : "cancel/clang",
									   CHAN_7, CHANF_OVERLAP,
									   clamp(csh_cancel_vol, 0.0, 1.0));

				// initStun pushes the owner into a new state, which can
				// destroy it outright - the 1.2 revenant crash. Guard stays.
				initStun(perfect);
				if(!owner) return;

				owner.GiveInventory("Cancel_JustStunned", 1);
			}
		}
	}


	// The windup split into telegraph, perfect band, and the rest.
	//
	// Clamped against each other here rather than at each reader, so a config
	// with a short window cannot put the band past the end of it - which would
	// make PERFECT unreachable instead of merely tight.
	clearscope static int, int, int WindupSplit()
	{
		int window = max(2, csh_critical_window);
		int lead = clamp(csh_perfect_lead, 0, window - 1);
		int band = clamp(csh_perfect_window, 1, window - lead);

		return window, lead, band;
	}

	// True inside the perfect band, which opens `lead` tics into the windup
	// rather than on its first tic. Before the band is an ordinary cancel.
	// Tics until this monster's next hit lands, or -1 when nothing is known.
	//
	// Read off the intent chain's tracker by NAME, never by a literal class
	// cast: that resolves at compile time and would make intent.txt a hard
	// dependency of this file. Null tracker = the chain is not loaded, or it
	// has not seen this attack land yet, and the caller falls back.
	int IntentTics() const
	{
		if(!owner || !csh_cancel_intent) return -1;

		let t = Cancel_IntentTracker(owner.FindInventory("Cancel_IntentTracker"));
		if(!t || t.intentTics <= 0) return -1;

		return t.intentTics;
	}

	// How much the attack this monster is mid-way through would have landed
	// for, or 0 if nothing is known about it.
	//
	// This is the number the mod could never produce before. PB's attacks do
	// not declare their damage anywhere a consumer can read - it is decided
	// inside action functions ZScript cannot see - so "how bad was the thing
	// you just cancelled" had no answer. The chain has one because it watched
	// the attack land and wrote down what it cost (intent.txt Teach, fed from
	// WorldThingDamaged's real e.Damage).
	//
	// Published for a consumer to read. Nothing in this mod puts it on screen.
	// What this monster is about to do, by name - PB's own state label, via
	// the attack table. "" when the table does not cover it, which a caller
	// must branch on: a blank callout is worse than no callout.
	String IntentMove() const
	{
		if(!owner || !csh_cancel_intent) return "";

		let t = Cancel_IntentTracker(owner.FindInventory("Cancel_IntentTracker"));
		if(!t || t.intentTics <= 0 || t.intentKey == 0) return "";

		let chain = Cancel_IntentChain(StaticEventHandler.Find("Cancel_IntentChain"));
		if(!chain) return "";

		return chain.MoveFor(t.intentKey);
	}

	// Everything that has to happen at the instant a cancel lands, while the
	// attack it cancelled is still readable. Two jobs, one call site:
	//
	//   - record the attack as cancelled, for the mastery readout
	//   - publish its NAME, for any mod that wants to say WHICH attack rather
	//     than just "COUNTERED"
	//
	// A cvar, so it costs no dependency in either direction: null when nobody
	// declared it, and a consumer resolves it the same way. Stamped with the
	// tic, because the value is only true for the tic it was written on - see
	// the cvar's own comment for why a reader must check that.
	//
	// Unnamed attacks publish NOTHING rather than an empty string: leaving the
	// stamp alone means a reader's tic test fails and it shows no label, which
	// is the honest outcome. 1461 of 1463 table rows carry a name, but one
	// learned purely from being hit has none.
	private void OnCancelLanded()
	{
		// Mastery first, and separately: it keys off the ATTACK, which is
		// known even for an attack the table has no name for, so an unnamed
		// attack still counts as cancelled.
		let t = Cancel_IntentTracker(owner ? owner.FindInventory("Cancel_IntentTracker") : null);
		let chain = Cancel_IntentChain(StaticEventHandler.Find("Cancel_IntentChain"));

		if(t && chain && t.intentTics > 0)
			chain.NoteCancelled(t.intentKey);

		String mv = IntentMove();
		if(mv.Length() == 0)
			return;

		let cv = CVar.FindCVar('csh_cancel_hitmove');
		let ct = CVar.FindCVar('csh_cancel_hitmove_tic');
		if(!cv || !ct)
			return;

		cv.SetString(mv);
		ct.SetInt(level.maptime);
	}

	// HOW the cancel was earned, published the same way its name is: a string
	// cvar plus the tic it was written on, so a consumer reads both from one
	// snapshot and ignores a stale value.
	//
	// Separate from csh_cancel_hitmove because they answer different
	// questions - that one is what the monster was ABOUT TO DO, this is what
	// the player DID about it - and a consumer wanting one should not have to
	// parse the other.
	private void PublishRoute(int route)
	{
		String r = RouteName(route);
		if(r.Length() == 0)
			return;

		let cv = CVar.FindCVar('csh_cancel_route');
		let ct = CVar.FindCVar('csh_cancel_route_tic');
		if(!cv || !ct)
			return;

		cv.SetString(r);
		ct.SetInt(level.maptime);
	}

	// A shot returned into the monster that fired it opens a cancel window on
	// that monster, for csh_cancel_parry_open tics. Called from the parry
	// side's RaiseImpact, on EV_SENDER only.
	//
	// A MECHANICAL link, with no visual of its own. Four telegraphs were built
	// here and deleted; a granted window changes what the player can DO next,
	// and nothing on screen claims otherwise.
	//
	// Writes the fallback window's fields on purpose, so the grant is
	// indistinguishable from a detected attack to everything downstream - the
	// stun and arcade's verdict all work with no code of their own. The PERFECT
	// band comes free with it: the first csh_perfect_lead tics of a grant are an
	// ordinary cancel and the band opens after them, exactly as on a real
	// windup, so the default grant (20) contains the whole default band (9 + 8).
	//
	// The grant lands on a monster the parry side has usually just staggered
	// for 35 tics (parry.zs:2920), which is why 20 is enough to be usable.
	//
	// CALLED ONLY FROM doEffect, servicing the args[2] request - the parry mod
	// is a separate archive and may not name this class.
	// Precedence between the two staggers is already settled and in the right
	// direction: the parry stun stands aside for Cancel_JustStunned
	// (parry.zs:2941-2946), so cancelling inside a grant wins.
	void OpenFromParry()
	{
		int tics = csh_cancel_parry_open;

		if(tics <= 0 || !csh_critical_enabled || !owner
		   || owner.health < 1 || isStunned || stunTime > 0)
			return;

		int age = owner.GetAge();
		parryUntil = max(parryUntil, age + tics);

		// A real swing stays in charge while it is running - a countdown to
		// the hit is a better window than a granted one - and the teardown in
		// doEffect hands over to the grant when that countdown ends. Without
		// recording parryUntil first, a grant landing mid-windup would be
		// zeroed by that teardown and silently do nothing.
		if(intentWindow)
			return;

		if(inAction && canStun)
			maxTime = max(maxTime, parryUntil);
		else
		{
			windowOpened = age;	// a new window, so the band restarts
			maxTime = parryUntil;
		}

		inAction = true;
		canStun = true;

		if(csh_debug_crits)
			Console.Printf("csh crit: %s opened by its own returned shot, %d tics",
						   owner.GetClassName(), parryUntil - age);
	}

	// Is this monster in a family removed from the cancel system?
	// See Cancel_IntentChain.IsIgnored for the rails on the match.
	bool IsFodder() const
	{
		if(!owner) return false;

		let t = Cancel_IntentTracker(owner.FindInventory("Cancel_IntentTracker"));
		if(!t || t.intentTics <= 0 || t.intentKey == 0) return false;

		let chain = Cancel_IntentChain(StaticEventHandler.Find("Cancel_IntentChain"));
		if(!chain) return false;

		return chain.IsIgnored(owner, t.intentKey);
	}

	int IntentDamage() const
	{
		if(!owner || !csh_cancel_intent) return 0;

		let t = Cancel_IntentTracker(owner.FindInventory("Cancel_IntentTracker"));
		if(!t || t.intentTics <= 0 || t.intentKey == 0) return 0;

		let chain = Cancel_IntentChain(StaticEventHandler.Find("Cancel_IntentChain"));
		if(!chain) return 0;

		return chain.DamageFor(t.intentKey);
	}

	// The decision with no readout attached.
	//
	// Split out because PublishVerdict runs it every tic for every monster,
	// where IsPerfectWindow's debug prints would be one console line per
	// monster per tic. The prints stay on the wrapper, which is still called
	// only at the moment of a hit.
	private bool PerfectNow(out bool viaIntent, out int measure)
	{
		viaIntent = false;
		measure = 0;

		if(!owner || !inAction) return false;

		int itics = IntentTics();

		if(itics > 0)
		{
			viaIntent = true;
			measure = itics;
			return itics <= max(1, csh_cancel_perfect);
		}

		int window, lead, band;
		[window, lead, band] = WindupSplit();

		measure = owner.GetAge() - windowOpened;
		return (measure >= lead && measure <= lead + band);
	}

	bool IsPerfectWindow()
	{
		if(!owner || !inAction) return false;

		// With the intent chain the band is anchored to the HIT, not to when
		// we noticed. That is the whole difference: the old band counted tics
		// from detection, which has no relationship to the swing, and the
		// three timing indicators that were built and deleted all failed on
		// exactly that (HANDOFF section 2).
		//
		// A separate cvar rather than reusing csh_perfect_lead/window: those
		// are archived in players' configs against the old meaning - tics
		// measured forward from detection on a 26-tic fixed window - and
		// silently redefining a number somebody tuned is worse than renaming
		// it. The old pair still governs the fallback path below.
		int itics = IntentTics();

		if(itics > 0)
		{
			bool perfect = itics <= max(1, csh_cancel_perfect);

			if(csh_debug_crits)
				Console.Printf("csh crit: cancel %d tics before the hit -> %s (intent)",
							   itics, perfect ? "PERFECT" : "normal");

			return perfect;
		}

		int window, lead, band;
		[window, lead, band] = WindupSplit();

		int into = owner.GetAge() - windowOpened;
		bool perfect = (into >= lead && into <= lead + band);

		if(csh_debug_crits)
			Console.Printf("csh crit: cancel %d tics into the windup -> %s (fallback)",
						   into, perfect ? "PERFECT" : "normal");

		return perfect;
	}

	// The first frame at or under a label that holds for a tic.
	//
	// Aiming at the label itself misses every attack opening on a zero-tic
	// frame, which is 89 of PB's 106. State.Tics and State.NextState are
	// readable (doombase.zs:584-586), so walk the fall-through once per monster
	// and aim at that.
	//
	// Where the opening frame is an A_Jump this finds the branch not taken.
	// MF_JUSTATTACKED covers the ones that are.
	private State FirstHeldFrame(State st)
	{
		int guard = 0;
		while(st && st.Tics == 0 && guard < 16)
		{
			st = st.NextState;
			guard++;
		}
		return st;
	}

	void initStun(bool perfect = false)
	{
		isStunned = true;
		stunTime = max(1, csh_critical_stuntime);
		parryUntil = 0;		// a grant is spent by the cancel it bought
		owner.tics = -1;
		owner.bNOPAIN = true;

		// A light on the staggered monster, because the stagger itself is
		// invisible: tics = -1 holds it on one frame, so the monster you
		// cancelled is the only thing on screen that does not move.
		//
		// Attached here rather than from the hit path so the glow and the stun
		// are the same window by construction - endStun is the only way out of
		// this state, including the death path in doEffect, so the light
		// cannot outlive the stagger. Before the SetState below, which can
		// destroy the owner outright.
		//
		// param is the pulse period in seconds: the engine multiplies it by
		// TICRATE for PulseLight (a_dynlight.cpp:911).
		if(csh_mark_glow)
		{
			int r = clamp(csh_mark_glowsize, 16, 512);

			owner.A_AttachLight('csh_cancel', DynamicLight.PulseLight,
								perfect ? Color(255, 196, 64)
										: Color(220, 232, 255),
								r / 2, r, 0,
								(0, 0, owner.height * 0.5), 0.4);
		}

		// Project Brutality defines a purpose-built Pain.Stun on its monsters;
		// prefer it over the generic Pain state where it exists, so a stagger
		// reads as a stagger instead of as an ordinary flinch.
		State st = owner.FindState("Pain.Stun");
		if(!st) st = owner.FindState("Pain");
		if(!st) st = owner.FindState("Spawn");

		if(st) owner.SetState(st);
	}

	void endStun()
	{
		isStunned = false;
		stunTime = 0;
		owner.tics = 1;
		owner.bNOPAIN = owner.default.bNOPAIN;

		// Unconditional: A_RemoveLight checks the light exists before it
		// deletes it (a_dynlight.cpp:951-956), so this is safe whether one
		// was ever attached or the cvar was turned off mid-stagger.
		owner.A_RemoveLight('csh_cancel');
	}

	override void doEffect()
	{
		super.doEffect();

		if(!owner) return;

		// A PARRY ASKING FOR A WINDOW. The parry mod puts a monster's own shot
		// back into it and that opens a cancel window - but OpenFromParry
		// writes this object's private window state, so it cannot be called
		// from another archive without binding this class at compile time.
		//
		// So it is a REQUEST on args[2], beside the verdict this already
		// publishes on args[0] and args[1]. `args` is an Actor field, so the
		// parry side needs no cast to write it and names no class of ours.
		// Cleared here whether or not the grant takes, because an uncleared
		// request would re-open the window every tic.
		if(args[2] != 0)
		{
			args[2] = 0;
			OpenFromParry();
		}

		// Publish FIRST, because every path below can return early - a dead
		// owner, and every single tic of an active stun. Publishing only at
		// the end left the verdict STALE on exactly those paths: a staggered
		// monster kept args[0] = 1 for the whole stagger, and a consumer
		// scoring one cancel per tic would have scored the entire stun.
		// Called again at the bottom so the value also reflects this tic.
		PublishVerdict();

		if(owner.health < 1)
		{
			// isStunned as well as stunTime. stunTime hits 0 on a tic that
			// returns early, so a monster killed on the very next tic would
			// reach here stunned with nothing left to count - and the cancel
			// light would sit on the corpse for the rest of the map.
			if(stunTime || isStunned) endStun();
			return;
		}
		if(stunTime)
		{
			owner.tics = -1;
			stuntime--;
			return;
		}

		if(!stunTime && isStunned) endStun();

		// ------------------------------------------------- the intent window
		// The primary signal. A learned attack reports the tics until its hit
		// lands, so the cancel window IS that countdown - it tracks the
		// monster's actual swing instead of being a fixed csh_critical_window
		// tics from whenever we happened to notice.
		//
		// This is the fix HANDOFF section 2 named as the precondition for
		// everything else: "fix the window so it tracks the monster, and close
		// the melee hole, before drawing anything else." Both hold here - the
		// chain learns melee and missile alike, because it watches hits land
		// rather than watching for a state label.
		//
		// Why this takes precedence rather than adding to the test below:
		// not coverage - measured in game, the fallback still opens 65 windows
		// to this path's 433 countdowns in a range session - but because its
		// window is a COUNTDOWN TO THE HIT. The fallback's is a fixed
		// csh_critical_window tics from whenever detection fired, which has no
		// relationship to how long that monster's swing takes. Only one of the
		// two can own the window, and a countdown that ends when the blow
		// lands is the one worth having.
		int itics = IntentTics();

		// Fodder opens no window. Cancelling a corpse-riser's swipe is not a
		// skill moment, and in a crowd those swipes are most of what is ever
		// cancellable - so the verdict would read "yes" almost continuously
		// and mean nothing.
		if(itics > 0 && IsFodder())
			itics = 0;

		if(itics > 0)
		{
			if(!intentWindow)
			{
				intentWindow = true;
				inAction = true;
				windowOpened = owner.GetAge();
			}

			// No maxTime: the countdown is the window, and it ends when the
			// hit lands or the monster changes its mind.
			canStun = true;

			if(csh_debug_crits && itics == 1)
			{
				String mv = IntentMove();

				Console.Printf("csh crit: %s hits in 1 tic for %d (%s)",
							   owner.GetClassName(), IntentDamage(),
							   mv.Length() > 0 ? mv : "intent, unnamed");
			}

			return;
		}

		if(intentWindow)
		{
			// The countdown ran out or the attack was abandoned.
			intentWindow = false;

			// A parry grant outlives the countdown it overlapped. The grant
			// keeps the swing's windowOpened, so PERFECT is not offered twice
			// for one window.
			if(parryUntil > owner.GetAge())
			{
				inAction = true;
				canStun = true;
				maxTime = parryUntil;
			}
			else
			{
				inAction = false;
				canStun = false;
			}
		}

		if(inAction && canStun && owner.getAge() > maxTime) canStun = false;

		// ----------------------------------------------- the fallback window
		// Everything below runs only for attacks the chain has not learned
		// yet - a monster's first swing of a kind in this session. It is the
		// old detection, kept because "no cancel at all until it has hit you
		// once" is a worse failure than a window that is merely approximate.
		//
		// Spot the tic an attack begins. Two signals, because the state test
		// alone barely works.
		//
		// SetState loops `while (tics == 0)` (p_mobj.cpp:533-616) and an A_Jump
		// return sets `tics = 0; continue;` (p_mobj.cpp:609), so a zero-tic
		// entry frame is gone before the next tic and polling curState cannot
		// see it. 89 of PB's 106 attack entries are zero-tic, so this caught 17.
		//
		// MF_JUSTATTACKED is a flag, not a state, so neither problem applies.
		// The engine sets it as it commits to a missile attack (p_enemy.cpp:2658)
		// and clears it when the monster goes back to chasing (p_enemy.cpp:2533),
		// so it holds for the whole windup.
		//
		// Melee gets no such flag - p_enemy.cpp:2642 is a bare SetState - hence
		// keeping the state test too. A melee-only monster with a zero-tic Melee
		// frame still opens no window. Nothing to hook.
		if(!entriesResolved)
		{
			entriesResolved = true;
			missileEntry = FirstHeldFrame(owner.MissileState);
			meleeEntry = FirstHeldFrame(owner.MeleeState);
		}

		bool attacking = owner.bJustAttacked;
		bool began = (attacking && !wasAttacking);
		wasAttacking = attacking;

		State cur = owner.curState;

		if(cur != lastState)
		{
			lastState = cur;

			if(cur && (cur == owner.MissileState || cur == owner.MeleeState ||
					   cur == missileEntry || cur == meleeEntry))
				began = true;
		}

		if(began)
		{
			inAction = true;
			canStun = true;
			windowOpened = owner.GetAge();
			maxTime = owner.GetAge() + max(1, csh_critical_window);

			if(csh_debug_crits)
				Console.Printf("csh crit: %s began an attack (age %d, via %s)",
							   owner.GetClassName(), owner.GetAge(),
							   attacking ? "flag" : "state");
		}

		if(inAction && owner.GetAge() > maxTime)
		{
			canStun = false;
			inAction = false;
		}

		PublishVerdict();
	}

	// THE CONTRACT with any consumer, Arcade Doom included.
	//
	//   0  not cancellable
	//   1  cancellable
	//   2  cancellable, and inside the perfect band
	//
	// `args[0]` because Amount, special1 and special2 are already taken by the
	// intent tracker. It is a plain native int on Actor, so a reader gets it
	// off the pointer FindInventory returns with no cast to this class - the
	// same dependency-free channel csh_intent_tics and Parry_Mark use.
	//
	// A VERDICT, never the inputs. A consumer computing `Amount <= band`
	// would be deciding what a cancel IS, just somewhere else - and it would
	// be wrong on the fallback path, where the window is genuinely open but
	// Amount is 0. Measured at 13-20% of all windows (26 of 120 in one
	// session, 65 of 433 in another), so deriving it would silently lose a
	// fifth of all cancels.
	private void PublishVerdict()
	{
		// args[1] is what the attack this would cancel is going to cost, for
		// arcade's DAMAGE DENIED. Published every tic, which also means the
		// value a consumer reads during a hit is last tic's - i.e. from
		// BEFORE initStun, which is the only moment it is still meaningful.
		// The original had to be careful to read it before stunning; here that
		// is structural rather than a rule to remember.
		// Nothing cancellable about a corpse or a monster already staggered.
		// Tested here rather than at the call sites so no future path can
		// publish a stale 1.
		if(!owner || owner.health < 1 || isStunned || !canStun)
		{
			args[0] = 0;
			args[1] = 0;
			return;
		}

		args[1] = IntentDamage();

		bool viaIntent;
		int measure;
		args[0] = PerfectNow(viaIntent, measure) ? 2 : 1;
	}
}
