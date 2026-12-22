# v16 Teil 0.2 network sizes

| network | quantity | level | value | source |
|---|---|---|---|---|
| DHN-A | consumer heat D_a [GWh/a] | measured | 640.351 | dispatch_hourly.csv Q_demand_total_MW, run SB-HK0-WP0-T0-none |
| DHN-A | network losses [GWh/a] | measured | 19.667 | dispatch_hourly.csv Q_loss_total_MW |
| DHN-A | D_a incl. losses [GWh/a] | measured | 660.018 | sum |
| DHN-A | peak consumer demand [MW] | measured | 200.72 | max hourly Q_demand_total_MW |
| DHN-A | P_peak incl. losses [MW] | measured | 203.19 | max hourly (Q_demand_total_MW + Q_loss_total_MW) |
| DHN-A | 99.9th percentile incl. losses [MW] | measured | 191.34 | hourly quantile |
| DHN-A | consumer heat D_a [GWh/a] | lowered supply | 640.351 | dispatch_hourly.csv Q_demand_total_MW, run SB-HK2-WP0-T0-none |
| DHN-A | network losses [GWh/a] | lowered supply | 13.244 | dispatch_hourly.csv Q_loss_total_MW |
| DHN-A | D_a incl. losses [GWh/a] | lowered supply | 653.595 | sum |
| DHN-A | peak consumer demand [MW] | lowered supply | 200.72 | max hourly Q_demand_total_MW |
| DHN-A | P_peak incl. losses [MW] | lowered supply | 202.53 | max hourly (Q_demand_total_MW + Q_loss_total_MW) |
| DHN-A | 99.9th percentile incl. losses [MW] | lowered supply | 190.77 | hourly quantile |
| DHN-A | consumer heat D_a [GWh/a] | lowered supply, 40 C return | 640.351 | dispatch_hourly.csv Q_demand_total_MW, run SB-HK2RL40-WP0-T0-none |
| DHN-A | network losses [GWh/a] | lowered supply, 40 C return | 12.518 | dispatch_hourly.csv Q_loss_total_MW |
| DHN-A | D_a incl. losses [GWh/a] | lowered supply, 40 C return | 652.869 | sum |
| DHN-A | peak consumer demand [MW] | lowered supply, 40 C return | 200.72 | max hourly Q_demand_total_MW |
| DHN-A | P_peak incl. losses [MW] | lowered supply, 40 C return | 202.45 | max hourly (Q_demand_total_MW + Q_loss_total_MW) |
| DHN-A | 99.9th percentile incl. losses [MW] | lowered supply, 40 C return | 190.69 | hourly quantile |
| DHN-A | consumer heat D_a [GWh/a] | lowered supply, 35 C return | 640.351 | dispatch_hourly.csv Q_demand_total_MW, run SB-HK2RL35-WP0-T0-none |
| DHN-A | network losses [GWh/a] | lowered supply, 35 C return | 11.792 | dispatch_hourly.csv Q_loss_total_MW |
| DHN-A | D_a incl. losses [GWh/a] | lowered supply, 35 C return | 652.143 | sum |
| DHN-A | peak consumer demand [MW] | lowered supply, 35 C return | 200.72 | max hourly Q_demand_total_MW |
| DHN-A | P_peak incl. losses [MW] | lowered supply, 35 C return | 202.37 | max hourly (Q_demand_total_MW + Q_loss_total_MW) |
| DHN-A | 99.9th percentile incl. losses [MW] | lowered supply, 35 C return | 190.6 | hourly quantile |
| DHN-A | nodes in model | all | 33 | nodes_summary.csv |
| DHN-A | pipes in model | all | 32 | pipes.csv |
| DHN-A | independent loops of the model graph (0 = tree) | all | 0 | networkx on pipes.csv |
| DHN-A | installed GCHP [MW] | all | 127.0 | configs/paper_2/Stadtbach_topo.yaml assets |
| DHN-A | installed GCHP [% of P_peak incl. losses, measured] | measured | 62.5 | capacity / P_peak |
| DHN-A | installed GCHP [% of P_peak, review paper] | review | 68.0 | review paper as quoted in order v16 Teil 0.2 |
| DHN-A | P_peak implied by the review share for GCHP [MW] | review | 186.8 | capacity / review share |
| DHN-A | installed WI [MW] | all | 45.0 | configs/paper_2/Stadtbach_topo.yaml assets |
| DHN-A | installed WI [% of P_peak incl. losses, measured] | measured | 22.1 | capacity / P_peak |
| DHN-A | installed WI [% of P_peak, review paper] | review | 24.0 | review paper as quoted in order v16 Teil 0.2 |
| DHN-A | P_peak implied by the review share for WI [MW] | review | 187.5 | capacity / review share |
| DHN-A | installed GT [MW] | all | 35.0 | configs/paper_2/Stadtbach_topo.yaml assets |
| DHN-A | installed GT [% of P_peak incl. losses, measured] | measured | 17.2 | capacity / P_peak |
| DHN-A | installed GT [% of P_peak, review paper] | review | 19.0 | review paper as quoted in order v16 Teil 0.2 |
| DHN-A | P_peak implied by the review share for GT [MW] | review | 184.2 | capacity / review share |
| DHN-A | installed BCHP [MW] | all | 14.5 | configs/paper_2/Stadtbach_topo.yaml assets |
| DHN-A | installed BCHP [% of P_peak incl. losses, measured] | measured | 7.1 | capacity / P_peak |
| DHN-A | installed BCHP [% of P_peak, review paper] | review | 8.0 | review paper as quoted in order v16 Teil 0.2 |
| DHN-A | P_peak implied by the review share for BCHP [MW] | review | 181.2 | capacity / review share |
| DHN-A | installed GB [MW] | all | 136.0 | configs/paper_2/Stadtbach_topo.yaml assets |
| DHN-A | installed GB [% of P_peak incl. losses, measured] | measured | 66.9 | capacity / P_peak |
| DHN-A | installed GB [% of P_peak, review paper] | review | 21.0 | review paper as quoted in order v16 Teil 0.2 |
| DHN-A | P_peak implied by the review share for GB [MW] | review | 647.6 | capacity / review share |
| DHN-A | installed EB (existing) [MW] | all | 9.9 | configs/paper_2/Stadtbach_topo.yaml assets |
| DHN-A | installed EB (existing) [% of P_peak incl. losses, measured] | measured | 4.9 | capacity / P_peak |
| DHN-A | installed EB (existing) [% of P_peak, review paper] | review | 5.3 | review paper as quoted in order v16 Teil 0.2 |
| DHN-A | P_peak implied by the review share for EB (existing) [MW] | review | 186.8 | capacity / review share |
| DHN-A | max hourly GB output (both boilers together) [MW] | measured | 65.8 | dispatch_per_asset.csv |
| DHN-B | consumer heat D_a [GWh/a] | measured | 11.742 | dispatch_hourly.csv Q_demand_total_MW |
| DHN-B | network losses [GWh/a] | measured | 2.42 | dispatch_hourly.csv Q_loss_total_MW |
| DHN-B | D_a incl. losses [GWh/a] | measured | 14.162 | sum |
| DHN-B | peak consumer demand [MW] | measured | 4.982 | max hourly Q_demand_total_MW |
| DHN-B | P_peak incl. losses [MW] | measured | 5.284 | max hourly sum |
| DHN-B | consumer heat D_a [GWh/a] | lowered supply | 11.742 | dispatch_hourly.csv Q_demand_total_MW |
| DHN-B | network losses [GWh/a] | lowered supply | 1.963 | dispatch_hourly.csv Q_loss_total_MW |
| DHN-B | D_a incl. losses [GWh/a] | lowered supply | 13.705 | sum |
| DHN-B | peak consumer demand [MW] | lowered supply | 4.982 | max hourly Q_demand_total_MW |
| DHN-B | P_peak incl. losses [MW] | lowered supply | 5.229 | max hourly sum |
| DHN-B | nodes in model | all | 15 | nodes_summary.csv |
| DHN-B | pipes in model | all | 14 | pipes.csv |
| DHN-B | independent loops of the model graph (0 = tree) | all | 0 | networkx on pipes.csv |
| DHN-B | installed BM (biomass) [MW] | all | 3.3 | configs/paper_2/Memmingen_P2_base.yaml assets |
| DHN-B | installed BM (biomass) [% of P_peak incl. losses, measured] | measured | 62.4 | capacity / P_peak |
| DHN-B | installed GB [MW] | all | 13.0 | configs/paper_2/Memmingen_P2_base.yaml assets |
| DHN-B | installed GB [% of P_peak incl. losses, measured] | measured | 246.0 | capacity / P_peak |
| DHN-B | installed CHP [MW] | all | 0.2 | configs/paper_2/Memmingen_P2_base.yaml assets |
| DHN-B | installed CHP [% of P_peak incl. losses, measured] | measured | 3.8 | capacity / P_peak |
| DHN-B | EB capacity in the v14/v15 runs [MW] | all | 0.0 | fixed_design.yaml ek_mw = 0, Q_ek_MW max = 0.00 |
