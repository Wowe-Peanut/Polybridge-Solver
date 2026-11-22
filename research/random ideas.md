RANDOM IDEAS:
- For roads my idea was to simply lock in a line of density that SIMP wasn't allowed to change during optimization, but that doesn't quite fix the problem of any edges that it generates being placed willy nilly along the road. Maybe you could wrap the road in a **super thin layer of 0 (or near zero) density** that it isn't allowed change **EXCEPT NEAR WHERE THE NODES ARE**. My thinking is that this might prevent the edges from connecting there at all.
    - **Alternatively, just edit the mesh to no longer have connectivity between the fixed density region at the surrounding region.**
    - Not sure which would be better. The zero density method might still place material right up to the thin nearly-0 layer because perhaps that is just artificially extending the length of the spring and so even though the density is zero, as soon as compliance stretches it past the width of the nonzero field it would start to bend still (because they're still connected) and so could still technically support it there.
    - **So I think deleting the connections there would be better,** same with the obstacle method, setting the density to zero means it might still rely on them being connected even with E=0
      - **And for the obstacles it might be better to add another constraint that prevents the boundary of the cutout from entering into that region.** It would be an inequality constraint, but perhaps soft constraints could be used. But I feel like unless you're cutting it real close to the obstacles path, just minimizing compliance will do the trick
  
- On the topic of soft constraints, it does minimize total compliance in some sense but I also need to not have the compliance be over the material limit for any of the individual elements.

- The splitting of connection for elements near the roads you will pretty much need to duplicate the nodes and have them in the same spot. Each side will need it's own unique boundary elements

- Polybridge doesn't consider shear forces so changing around the D matrix (from stress = D*strain) to have negligible shear would mean the FEM stem wouldn't consider shear forces (but if it's totally zero with the same 3x3 D formulation has the textbook's method it would introduce a singularity)

- First a node on self-weight SIMP to keep in mind for current idea: it needs to take into account density parameter so that it reduces the pull from gravity on it. And maybe if there is an epsilon for density to avoid divide by zero than offset the density by that much for self weight so that self weight is actually zero at nodes at or close to that minimum density. 



- AXIAL BAR OPTIMIZATION IDEA:
  **Below is my original idea but optimization over positions is crazy so maybe you could literally just place a node at every space in a grid and connect nodes to all other nodes within building distance, set the road edges to fixed road density. Maybe for the different metal and wood lengths you could restrict the possible densities of those longer elements to not stay within the wood intermediate densities (either full metal or nothing)**


  **Honestly b/c polybridge doesn't consider shear in the forces the axial bar optimization method might just be the better idea. It will also eliminate the need to convert a density field into a polybridge design which would also make it easier to design COST functions that could be optimized over. Some other hard constraint (max cost) or soft constraint (just try and minimize price) could be used by mapping element density to closest material and it's cost (or some sort of interpolation which would be smoother) and it's length to estimate the cost of each intermediate element. I don't know if optimality criteria would works with multiple constraints but I believe I read that MMA (method of moving asymptotes does).**

  Maybe you cater it more to the axial element style of poly bridge by fixing the number of nodes N with B of them, B<N, bridge elements whose positions are locked and connections to each other locked. But then the remaining non bridge L nodes (L=N-B) are connected to all other nodes with density parameter for each combination. Non bridge can be connected to bridge and each other but don't add edges between bridge nodes except for the ones that are already prescribed. 

  EXCEPT, the edges must be less than material max distance and those edges must make all modes strongly connected. Then your optimization parameters are densities and positions with the constraints.

  Now maybe instead of not having edges longer than max material length just put a multiplier function on the densities that gets near zero when over the distance and closer to 1 within the boundary, maybe like a sigmoid because we still want it to slope towards them being closer to encourage exploration of different connections. 

  SIMP already tells us how to derive in terms of densities but what about positions. The actual connectivity never changes which is nice, but the rotation matrices that project nodal forces to the axial directions as we as the lengths of the nodes does change. Of everything is connected to everything (roughly). One, that makes for a dense matrix, although maybe you can zero out small enough values for edges far away? But that wouldn't allow for a nonzero gradient for the optimizer to explore different activated edge connections. Two, it would make for a very non sparse matrix. And when calculating the gradients every element would have a factor based on positions.

  Maybe both ideas could be remedied by changing the scalar function to zero out beyond some radius R.  Maybe 2 times the material distance MD is reasonable.  Maybe you could also initialize the points on a grid and only have them connected to neighbors within that radius 2MD but still have the scalar function for those within MD are scaled ~2 and those between MD and 2MD are scaled close to zero but not quite and there's still a connection and a non zero gradient. But no new connections are added. You would also need to have some penalty for the distances becoming greater than 2MD so connections aren't permanently severed. 

  In poly bridge you rarely have edges shorter than some distance so I don't think your initial grid would need to be too densely populated. Say grid size was 1/2 MD then each node would have a diamond of 13 strong connections (center, two in each direction, four diagonals. And a number more weak ones. Maybe 30 total? So then you only actually have N*30 connections... still a shit load huh. 