// Gives Cancel_Controller to every monster.
// Registered in mapinfo.txt; an unregistered EventHandler never runs.
class Cancel_Attach : EventHandler
{
	override void WorldThingSpawned(WorldEvent e)
	{
		if (e.Thing && e.Thing.bISMONSTER)
			e.Thing.GiveInventory("Cancel_Controller", 1);
	}

	override void WorldLoaded(WorldEvent e)
	{
		// Four AllActorClasses sweeps per map load; the first three measured 8 ms total on the full stack.
		Cancel_SelfTest.IntentKeys();
		Cancel_SelfTest.BossCoverage();
		Cancel_SelfTest.AttackMastery();
		Cancel_SelfTest.CancelRoutes();
	}
}
