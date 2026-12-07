// Gives Cancel_Controller to every monster.
// Registered in mapinfo.txt; an unregistered EventHandler never runs.
class Cancel_Attach : EventHandler
{
	override void WorldThingSpawned(WorldEvent e)
	{
		if (e.Thing && e.Thing.bISMONSTER)
			e.Thing.GiveInventory("Cancel_Controller", 1);
	}
}
