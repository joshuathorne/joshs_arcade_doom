// Attaches the cancel controller to every monster.
//
// Moved out of Arcade Doom's criticalShotsHandler, which gave Cancel_Controller
// and csh_Brain together. Each mod now gives its own: arcade cannot be the
// thing that installs the cancel system, or removing arcade removes cancels.
//
// Registered in ZMAPINFO. An unregistered EventHandler compiles clean and
// silently never runs.
class Cancel_Attach : EventHandler
{
	override void WorldThingSpawned(WorldEvent e)
	{
		if (e.Thing && e.Thing.bISMONSTER)
			e.Thing.GiveInventory("Cancel_Controller", 1);
	}

	// The key-hash check ran at every WorldLoaded from arcade's SweepArt.
	// Same cadence here, so the one measurable property of the chain keeps
	// reporting.
	override void WorldLoaded(WorldEvent e)
	{
		// Four sweeps of AllActorClasses, measured at 8ms TOTAL for the first
		// three on the real stack - keys 7, bosses 0, mastery 1 - once per map
		// load. They walk overlapping sets and could share one pass; at that
		// cost it would be four clear functions merged into one for nothing.
		Cancel_SelfTest.IntentKeys();
		Cancel_SelfTest.BossCoverage();
		Cancel_SelfTest.AttackMastery();
		Cancel_SelfTest.CancelRoutes();
	}
}
