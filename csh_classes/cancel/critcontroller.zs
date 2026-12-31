class Cancel_Controller : inventory
{
	int stunTime;
	int maxTime;

	int windowOpened;	// owner age when the attack window opened
	State lastState;	// for spotting the tic an attack begins
	bool wasAttacking;	// previous tic's MF_JUSTATTACKED
	State missileEntry;	// first held frame under Missile:
	State meleeEntry;	// first held frame under Melee:
	bool entriesResolved;
	bool inAction;
	bool canStun;
	bool isStunned;

	// True while the intent chain drives the window.
	bool intentWindow;

	// Owner age a parry grant runs to, 0 for none. The grant writes the fallback
	// window's fields; this lets the intent teardown tell a live grant from a stale maxTime.
	int parryUntil;

	// The last cancel to land: its tic (-1 for none; maptime 0 is real), whether it was PERFECT, and the
	// damage it denied. csh_Brain scores it; AddInventory puts this item ahead of csh_Brain, so a hit
	// reaches here first (inventory_util.zs:31-46).
	int landedTic;
	bool landedPerfect;
	int landedCost;

	// Identity of the last damage pass; see csh_Brain.ModifyDamage.
	private Actor dupInflictor;
	private int dupTic;
	private Name dupType;

	override void AttachToOwner(Actor other)
	{
		super.AttachToOwner(other);
		landedTic = -1;
	}

	// Arcade's csh_JustAttacked token, resolved by name so arcade stays optional.
	private static bool ArcadeAlreadyScaled(Actor who)
	{
		if (!who)
			return false;

		Name n = 'csh_JustAttacked';
		let c = (class<Inventory>)(n);
		return c && who.CountInv(c) > 0;
	}

	// Cancel routes, read off the damage event. Any hit inside a window would
	// cancel by accident (measured 3-6 of 13 monsters cancelable at once).
	//   GROIN  PB replaces the damage type with "Dick" from the monster's
	//          posDickHB hitbox (MathNMixins.zsc:494-500); bullet weapons only.
	//   MELEE  PB melee moves have their own actors and damage types.
	// Strings and names only: a PB class literal would make PB a load dependency.
	enum Cancel_Move
	{
		CANCEL_NONE = 0,
		CANCEL_KICK,
		CANCEL_PUNCH,
		CANCEL_KNIFE,
		CANCEL_GROIN,
		CANCEL_ANY,			// csh_cancel_deliberate off: an unnamed hit
		CANCEL_MELEE,		// a hit from the melee weapon in hand (SwingHit)
		CANCEL_CLOSE,		// without PB: a hit from within csh_cancel_close
		CANCEL_AIRKICK,		// a kick thrown in the air (CSH_Game.AirKicks)
		CANCEL_SLIDE,		// a hit from the player's slide (CSH_Game.SlideHit)
		CANCEL_DROPKICK,	// PB's kick out of a dash (CSH_Game.DropKicks)
	}

	// Which melee move dealt this hit, or CANCEL_NONE. The punch allow-list matches
	// CSH_ScoreHandler.PunchByName.
	// 'ExtremePunches' (MELEE.dec:1570) covers four kicks and 646 monster states,
	// so it identifies nothing. MeleeStrikeSuperRound (MELEE.dec:1822) is a kick.
	// PB's kicks (BaseWeapon_Melee.zsc, DoKick): AirKick fires AirKickAttack, DropKick (in a
	// dash) DropKickAttack, each with a Super twin. AirKickAttack carries damage type Kick and the
	// rest ExtremePunches (MELEE.dec:1614-1649), so the class name decides before the damage type does. Brutal Doom
	// Platinum 4 kicks with MeleeAttack and MeleeAttackAir, ExtremePunches under berserk
	// (WeaponBase.txt:82, Melee.txt:188, :467). Every game's slide comes first (CSH_Game.SlideHit).
	// Without PB, the game's own fists and swings (CSH_Game), and no move for a hit the name rules would
	// misname (CSH_Game.MisnamedMove). Then the name rules, and last, in every game, a swing of the melee
	// weapon in hand (SwingHit).
	clearscope static int MeleeMove(Name damageType, Actor inflictor, Actor source = null,
									Actor victim = null, int flags = 0)
	{
		if(CSH_Game.SlideHit(source, damageType, inflictor)) return CANCEL_SLIDE;

		if(source && !CSH_Game.PB())
		{
			if(CSH_Game.FistHit(source, damageType, inflictor))   return CANCEL_PUNCH;
			if(CSH_Game.CleaveHit(source, damageType, inflictor)) return CANCEL_KNIFE;

			if(CSH_Game.KickHit(damageType, inflictor))
				return CSH_Game.AirKickHit(inflictor) ? CANCEL_AIRKICK : CANCEL_KICK;

			if(CSH_Game.MisnamedMove(inflictor)) return CANCEL_NONE;
		}

		String cn = "";

		if(inflictor)
		{
			cn = String.Format("%s", inflictor.GetClassName());
			cn = cn.MakeLower();
		}

		if(cn.IndexOf("dropkick") >= 0)
			return CANCEL_DROPKICK;

		if(cn.IndexOf("airkick") >= 0 || cn == "meleeattackair")
			return CANCEL_AIRKICK;

		if(cn == "meleeattack")
			return CANCEL_KICK;

		String dt = String.Format("%s", damageType);
		dt = dt.MakeLower();

		// PB's damage type case differs between DECORATE and ZScript.
		if(dt == "kick" || dt == "lowkick" || cn.IndexOf("kick") >= 0 || cn == "meleestrikesuperround")
			return CANCEL_KICK;

		if(cn.IndexOf("knife") >= 0)
			return CANCEL_KNIFE;

		switch(inflictor ? inflictor.GetClassName() : 'None')
		{
			case 'MeleeStrike1':
			case 'MeleeStrike2':
			case 'MeleeStrike1Smash':
			case 'MeleeStrike2Smash':
			case 'MeleeStrikeSuperHook':
			case 'BloodPunchPuff':
			case 'BPImpactPuff':
			case 'MeleeAttackLeft':
			case 'MeleeAttackLeftStrong':
			case 'MeleeAttackRight':
			case 'MeleeAttackUppercut':
				return CANCEL_PUNCH;
		}

		return SwingHit(inflictor, source, victim, flags) ? CANCEL_MELEE : CANCEL_NONE;
	}

	// A hit from the melee weapon in hand: its puff, or the hit itself (PB's axe and chainsaw,
	// Doom's chainsaw). Thrown and fired things are out by class: the engine clears +MISSILE on the
	// actor when it explodes (p_mobj.cpp:1689) and Hexen's flechette clears it at rest (flechette.zs
	// A_CheckThrowBomb2), while the class default keeps it. Radius damage carries DMG_EXPLOSION
	// (p_map.cpp:6379). A status the victim carries strikes as the victim (CSH_HitLocation.Striker),
	// and Meteor Smash's blast is a move of its own (CSH_ScoreHandler.SmashHit). Zaps and bolts that strike as the
	// player are their own hits (CSH_Game.PawnStrike).
	clearscope static bool SwingHit(Actor inflictor, Actor source, Actor victim, int flags)
	{
		let w = CSH_Game.Held(source);
		if(!w || !w.bMeleeWeapon || (flags & DMG_EXPLOSION)) return false;
		if(!inflictor) return true;

		return inflictor != victim && !inflictor.default.bMissile
			&& inflictor.GetClassName() != 'MeteorSmash_Blast' && !CSH_Game.PawnStrike(inflictor, source);
	}

	// Which route earns this hit a cancel; CANCEL_NONE means no cancel.
	// Without PB, whose groin zone is the ranged route, a point-blank hit takes its place.
	clearscope static int CancelRoute(Name damageType, Actor inflictor, Actor source = null,
									  Actor victim = null, int flags = 0)
	{
		int move = MeleeMove(damageType, inflictor, source, victim, flags);

		if(!csh_cancel_deliberate)
			return move != CANCEL_NONE ? move : CANCEL_ANY;

		if(csh_cancel_on_groin && damageType == 'Dick')
			return CANCEL_GROIN;

		if(MoveAllowed(move))
			return move;

		if(csh_cancel_on_close && source && victim && !CSH_Game.PB()
		   && source.Distance3D(victim) <= max(0.0, csh_cancel_close))
			return CANCEL_CLOSE;

		return CANCEL_NONE;
	}

	// Whether the gate's switch for this melee move is on.
	clearscope static bool MoveAllowed(int move)
	{
		switch(move)
		{
			case CANCEL_KNIFE:
			case CANCEL_MELEE:    return csh_cancel_on_melee;
			case CANCEL_PUNCH:    return csh_cancel_on_punch;
			case CANCEL_KICK:     return csh_cancel_on_kick;
			case CANCEL_AIRKICK:  return csh_cancel_on_airkick;
			case CANCEL_DROPKICK: return csh_cancel_on_dropkick;
			case CANCEL_SLIDE:    return csh_cancel_on_slide;
		}

		return false;
	}

	// Separate from the roll so the self-test checks the boundary without
	// consuming gameplay RNG.
	clearscope static bool GroinTakes(int roll)
	{
		return roll <= clamp(csh_cancel_groin_chance, 0, 100);
	}

	// The route's word; `inflictor` is the hit that took it.
	clearscope static String RouteName(int route, Actor inflictor)
	{
		switch(route)
		{
			case CANCEL_KICK:  return "KICK";
			case CANCEL_AIRKICK:  return "AIR KICK";
			case CANCEL_DROPKICK: return "DROPKICK";
			case CANCEL_SLIDE: return "SLIDE";
			case CANCEL_PUNCH: return "PUNCH";
			case CANCEL_KNIFE: return KnifeWord(inflictor);
			case CANCEL_GROIN: return "LOW BLOW";
			case CANCEL_MELEE: return "MELEE";
			case CANCEL_CLOSE: return "POINT BLANK";
		}
		return "";
	}

	// PB's quick knife, KnifeSwing and SuperKnifeSwing : KnifeSwing (MELEE.dec:1851, :1892), is KNIFE in every
	// game, PB over Hexen included; any other swing is the game's own (CSH_Game.CleaveWord).
	clearscope static String KnifeWord(Actor inflictor)
	{
		Name pbKnife = 'KnifeSwing';
		class<Actor> knife = pbKnife;

		if(inflictor && CSH_ScoreHandler.DescendsFrom(inflictor.GetClass(), knife)) return "KNIFE";
		return CSH_Game.CleaveWord(inflictor);
	}

	override void ModifyDamage(int damage, Name damageType, out int newdamage, bool passive, Actor inflictor, Actor source, int flags)
	{
		if(!passive) return;

		inflictor = CSH_HitLocation.Striker(inflictor);

		// PB's second pass over one bullet; csh_Brain.ModifyDamage has the mechanism.
		if(inflictor && inflictor == dupInflictor && level.maptime == dupTic
		   && damageType == dupType)
			return;

		dupInflictor = inflictor;
		dupTic = level.maptime;
		dupType = damageType;

		if(isStunned)
		{
			double a;
			a = max(1, ApplyDamageFactors(GetClass(), damageType, damage, int(damage * csh_critical_factor_r)));

			// csh_JustAttacked marks a hit arcade already multiplied (headshot,
			// backstab); skip the stun multiplier on it.
			if(owner.CountInv("Cancel_JustStunned")
			   || (csh_critical_dontmultiply && ArcadeAlreadyScaled(owner)))
				a = damage;

			newDamage = int(a);
		}

		// Cancel landing. newdamage aliases the running value
		// (GetModifiedDamage, p_mobj.cpp:7657), so multipliers from both mods compose.
		int route = CANCEL_NONE;

		if(!isStunned && canStun && damage > 0
		   && csh_critical_enabled && source && source.player)
			route = CancelRoute(damageType, inflictor, source, owner, flags);

		// Low blow roll lives here, in play scope: CancelRoute is clearscope and
		// gameplay RNG there would desync a netgame.
		if(route == CANCEL_GROIN && !GroinTakes(random[CshGroin](1, 100)))
		{
			route = CANCEL_NONE;

			if(csh_debug_crits)
				Console.Printf("csh cancel: low blow on %s did not take"
							   " (%d%%)", owner.GetClassName(),
							   clamp(csh_cancel_groin_chance, 0, 100));
		}

		if(csh_debug_crits && route == CANCEL_NONE && canStun
		   && damage > 0 && source && source.player && csh_cancel_deliberate)
			Console.Printf("csh cancel: %s was open, hit by %s/%s - no route",
						   owner.GetClassName(), damageType,
						   inflictor ? inflictor.GetClassName() : 'none');

		if(route != CANCEL_NONE)
		{
			bool perfect = PerfectNow();

			if(csh_debug_crits)
				Console.Printf("csh crit: cancel landed, %d tics to the hit, %d into the windup -> %s",
							   IntentTics(), owner.GetAge() - windowOpened,
							   perfect ? "PERFECT" : "normal");

			landedTic = level.maptime;
			landedPerfect = perfect;
			landedCost = IntentDamage();

			double f = csh_critical_factor;
			if(perfect) f *= csh_perfect_bonus;

			newdamage = max(1, int(damage * f));

			// Before initStun: IntentMove() needs intentTics > 0, and the
			// stagger zeros the countdown.
			OnCancelLanded();
			PublishRoute(route, inflictor);

			// Confirmation sound on the owner, distance-attenuated. CHAN_7 is
			// otherwise unused.
			if(csh_cancel_vol > 0)
				owner.A_StartSound(perfect ? "cancel/perfect"
										   : "cancel/clang",
								   CHAN_7, CHANF_OVERLAP,
								   clamp(csh_cancel_vol, 0.0, 1.0));

			// initStun changes state and can destroy the owner.
			initStun(perfect);
			if(!owner) return;

			owner.GiveInventory("Cancel_JustStunned", 1);
		}
	}


	// Fallback windup split into window, lead and perfect band, clamped so the
	// band always fits inside the window.
	clearscope static int, int, int WindupSplit()
	{
		int window = max(2, csh_critical_window);
		int lead = clamp(csh_perfect_lead, 0, window - 1);
		int band = clamp(csh_perfect_window, 1, window - lead);

		return window, lead, band;
	}

	// Tics until this monster's next hit lands, or -1 when unknown.
	int IntentTics() const
	{
		if(!owner || !csh_cancel_intent) return -1;

		let t = Cancel_IntentTracker(owner.FindInventory("Cancel_IntentTracker"));
		if(!t || t.intentTics <= 0) return -1;

		return t.intentTics;
	}

	// The current attack's name from the table, or "" when unnamed.
	String IntentMove() const
	{
		if(!owner || !csh_cancel_intent) return "";

		let t = Cancel_IntentTracker(owner.FindInventory("Cancel_IntentTracker"));
		if(!t || t.intentTics <= 0 || t.intentKey == 0) return "";

		let chain = Cancel_IntentChain(StaticEventHandler.Find("Cancel_IntentChain"));
		if(!chain) return "";

		return chain.MoveFor(t.intentKey);
	}

	// At cancel time: records the attack as canceled and publishes its name to
	// csh_cancel_hitmove plus csh_cancel_hitmove_tic. Unnamed attacks leave the stamp unchanged.
	private void OnCancelLanded()
	{
		// Mastery is keyed by attack, so unnamed attacks still count.
		let t = Cancel_IntentTracker(owner ? owner.FindInventory("Cancel_IntentTracker") : null);
		let chain = Cancel_IntentChain(StaticEventHandler.Find("Cancel_IntentChain"));

		if(t && chain && t.intentTics > 0)
			chain.NoteCanceled(t.intentKey);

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

	private void PublishRoute(int route, Actor inflictor)
	{
		String r = RouteName(route, inflictor);
		if(r.Length() == 0)
			return;

		let cv = CVar.FindCVar('csh_cancel_route');
		let ct = CVar.FindCVar('csh_cancel_route_tic');
		if(!cv || !ct)
			return;

		cv.SetString(r);
		ct.SetInt(level.maptime);
	}

	// Opens a cancel window for csh_cancel_parry_open tics after a parried shot
	// hits its shooter. Called only from doEffect via the args[2] request.
	// The parry stun is typically 35 tics (parry.zs:2920) and yields to
	// Cancel_JustStunned (parry.zs:2941-2946).
	void OpenFromParry()
	{
		int tics = csh_cancel_parry_open;

		if(tics <= 0 || !csh_critical_enabled || !owner
		   || owner.health < 1 || isStunned || stunTime > 0)
			return;

		int age = owner.GetAge();
		parryUntil = max(parryUntil, age + tics);

		// An intent countdown keeps the window; the doEffect teardown hands over
		// to parryUntil when it ends.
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

	// True when this monster's family is removed from the cancel system.
	// See Cancel_IntentChain.IsIgnored.
	bool IsFodder() const
	{
		let chain = Cancel_IntentChain(StaticEventHandler.Find("Cancel_IntentChain"));
		if(!owner || !chain) return false;

		let t = Cancel_IntentTracker(owner.FindInventory("Cancel_IntentTracker"));

		return chain.IsIgnored(owner, t && t.intentTics > 0 ? t.intentKey : 0);
	}

	// Damage the current attack would deal (learned in Teach), or 0 when unknown.
	int IntentDamage() const
	{
		if(!owner || !csh_cancel_intent) return 0;

		let t = Cancel_IntentTracker(owner.FindInventory("Cancel_IntentTracker"));
		if(!t || t.intentTics <= 0 || t.intentKey == 0) return 0;

		let chain = Cancel_IntentChain(StaticEventHandler.Find("Cancel_IntentChain"));
		if(!chain) return 0;

		return chain.DamageFor(t.intentKey);
	}

	// True when a cancel this tic is PERFECT. Intent path: the last csh_cancel_perfect tics before the
	// hit. Fallback path: csh_perfect_window tics, opening csh_perfect_lead into the windup.
	private bool PerfectNow() const
	{
		if(!csh_perfect_enabled || !owner || !inAction) return false;

		int itics = IntentTics();

		if(itics > 0) return itics <= max(1, csh_cancel_perfect);

		int window, lead, band;
		[window, lead, band] = WindupSplit();

		int into = owner.GetAge() - windowOpened;
		return into >= lead && into < lead + band;
	}

	// First frame at or under a label that holds for a tic. 89 of PB's 106 attack
	// entries are zero-tic (State.Tics/NextState, doombase.zs:584-586).
	// An A_Jump opening yields the branch not taken; MF_JUSTATTACKED covers the rest.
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
		parryUntil = 0;		// a cancel spends the grant
		owner.tics = -1;
		owner.bNOPAIN = true;

		// Stagger light; endStun is the only exit, so it cannot outlive the stun.
		// Attached before SetState, which can destroy the owner.
		// param is the pulse period in seconds (a_dynlight.cpp:911).
		if(csh_mark_glow)
		{
			int r = clamp(csh_mark_glowsize, 16, 512);

			owner.A_AttachLight('csh_cancel', DynamicLight.PulseLight,
								perfect ? Color(255, 196, 64)
										: Color(220, 232, 255),
								r / 2, r, 0,
								(0, 0, owner.height * 0.5), 0.4);
		}

		// The stagger holds the monster's Pain frame. PB's Pain.Stun is its electrocution, StunElectrocute sparks for
		// the stun grenade's Stun damage (IMPS.dec:705-717, ThrownGrenades.zs), so a kick or punch that staggered
		// through it read as an electric hit and a kill during it scored SHORT CIRCUIT (CSH_ElemKill.Stunned; user,
		// 2026-12-21: "electrical callouts during a melee brawl").
		State st = owner.FindState("Pain");
		if(!st) st = owner.FindState("Spawn");

		if(st) owner.SetState(st);
	}

	void endStun()
	{
		isStunned = false;
		stunTime = 0;
		if(owner.health > 0) owner.tics = 1;	// a corpse keeps its death frame
		owner.bNOPAIN = owner.default.bNOPAIN;

		// A_RemoveLight checks existence first (a_dynlight.cpp:951-956).
		owner.A_RemoveLight('csh_cancel');
	}

	override void doEffect()
	{
		super.doEffect();

		if(!owner) return;

		// args[2] is the parry mod's window request; it cannot name this class.
		// Cleared unconditionally so it fires once.
		if(args[2] != 0)
		{
			args[2] = 0;
			OpenFromParry();
		}

		if(owner.health < 1)
		{
			// isStunned too: stunTime can reach 0 on an early-return tic, which
			// would leave the light on the corpse.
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

		if(IsFodder())
		{
			intentWindow = inAction = canStun = false;
			return;
		}

		// Intent window: the countdown to the hit is the window. Takes precedence
		// over the fallback (measured 433 intent windows to 65 fallback in one session).
		int itics = IntentTics();

		if(itics > 0)
		{
			if(!intentWindow)
			{
				intentWindow = true;
				inAction = true;
				windowOpened = owner.GetAge();
			}

			// No maxTime: the window ends with the countdown.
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
			// Countdown ended or the attack was abandoned.
			intentWindow = false;

			// A live parry grant continues with the same windowOpened, so PERFECT
			// is offered once per window.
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

		// Fallback window, for attacks the chain has not learned.
		// SetState skips zero-tic frames within one tic (p_mobj.cpp:533-616, :609),
		// so polling curState misses them. MF_JUSTATTACKED is set on missile commit
		// (p_enemy.cpp:2658) and cleared on chase (p_enemy.cpp:2533). Melee has no
		// flag (p_enemy.cpp:2642), so the state test stays.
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
	}
}
