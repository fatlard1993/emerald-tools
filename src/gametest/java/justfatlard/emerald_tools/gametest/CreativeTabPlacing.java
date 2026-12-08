package justfatlard.emerald_tools.gametest;

import justfatlard.emerald_tools.EmeraldTools;
import justfatlard.pandorical.gametest.CreativePlacing;
import justfatlard.pandorical.gametest.Smoke;
import net.fabricmc.fabric.api.client.gametest.v1.FabricClientGameTest;
import net.fabricmc.fabric.api.client.gametest.v1.context.ClientGameTestContext;
import net.minecraft.world.item.CreativeModeTabs;
import net.minecraft.world.item.Items;

/**
 * The emerald tools rank above diamond and below netherite, so they sit straight after the
 * diamond ones: the four tools in Tools and Utilities, and the sword, spear and axe in Combat.
 */
public final class CreativeTabPlacing implements FabricClientGameTest {
	private static final String MOD_ID = "emerald-tools-justfatlard";

	@Override
	public void runTest(ClientGameTestContext context) {
		Smoke.run(context, MOD_ID, session -> CreativePlacing.check(session, MOD_ID)
			.after(CreativeModeTabs.TOOLS_AND_UTILITIES, Items.DIAMOND_HOE,
				EmeraldTools.EMERALD_SHOVEL, EmeraldTools.EMERALD_PICKAXE, EmeraldTools.EMERALD_AXE, EmeraldTools.EMERALD_HOE)
			.after(CreativeModeTabs.COMBAT, Items.DIAMOND_SWORD, EmeraldTools.EMERALD_SWORD)
			.after(CreativeModeTabs.COMBAT, Items.DIAMOND_SPEAR, EmeraldTools.EMERALD_SPEAR)
			.after(CreativeModeTabs.COMBAT, Items.DIAMOND_AXE, EmeraldTools.EMERALD_AXE)
			.verify());
		System.out.println("[emerald-tools test] PASSED CreativeTabPlacing");
	}
}
