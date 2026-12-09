<!-- - Simple Level 1 Bridge -->
<!-- - Convergence Study on simple bridge -->
<!-- - Validation & Verification -->

	Verification - did you solve the equations correctly
		FEM L2 error converges within 1%
			Not at expected rate, tb mentions that this happens when the solution is not smooth
			I'm guessing it's from the discontinuous material jumps between cells, more experimentation to be done

		SIMP compliance converges
		
		FEM patch test:
			Define linear displacement field: u(x, y) = Ax + By (make sure at least one point is fixed) so that the strains (derivatives of disp) are constant and therefore the stresses are constant because we have a constant material. Then calculate traction at boundaries and solve with your solver. The solver should recreate the constant field exactly.
		
		Element stiffness matrices are symmetric and have non-negative eigenvectors
		Everything is in equilibrium (i.e. low residual ||Ku - f||)


	Validation - are we solving the right equations
		plugging back into Polybridge

- Rough slide draft --> NO FORMATTING

- Clean up, timing, practice, speaker notes

- 


<!-- -  TB Chpt 9 proper readthrough -->

<!-- -  Formulate the optimization problem

	*Compliance minimization, piecewise SIMP for self weight, clamped OC
	*After a number of iterations shrink target volume and stop once elements reach max stress (or fraction of it) -->
	
<!--
-  Calculate and finalize PB material coefficients
	1pg = 4kg
    1pN = 4N

	# SOURCES OF ERROR BTW might be a good slide
	*Assumptions:
		Approximating rigid bodies with large E
		A = 1 -> Assume constant cross sectional area of one for all materials
	
		e = Break strain = 0.005 (deflection of 0.01 at 2m element)

		Given strength is at max length -> PB physics engine doesn't take length into account for the provided strength value
											so I'm assuming that strength value is at max length. This means the simulations will
											think that 


		Assume wood at max length has same weight as two nodes -> unlike PB bridge which doesn't take wood length into consideration
																	for it's weight, I do. I do because I need density value for SIMP to
																	work. This means that it will wrongly (according to PB) assume that
																	smaller elements weigh less and will probably graviate towards using
																	them. Maybe in 2nd optimization step tho now that it's working with
																	the final lengths of material it can just use the standard weight
																	for all regardless of length.

		Road density computed at max length (because it has a +0.5 term)

		Assume poisson ratio of 1/3 because it is the effective poisson ratio of a pin truss system in a plane-stress model which
		is what the final bridge will be (roughly) so long as the distribution of angles if roughly isotropic which because this is
		meant to be simulated a full dense grid elements connected in all directions I think that's fine.
	   **STILL NEED SOURCE FOR THE v=1/3 thingy**

	*Node weight = 0.25pg = 4kg

	*Wood: 
		0.25m -> 2.02m (allows for clean diagonal connections)
		Weight at max length = 0.5pg = 2kg  -> Density = 1kg/m^2
		Strength: 200pN = 800N

		E = F/(Ae) = 800N / (1m^2 * 0.005) = 160000 N/m^2

	*Road: 
		Length: 	0.25m -> 2m max
		Weight: 	0.5pg + 0.25pg/m -> 2kg + 1kg/m -> Max 4kg -> Density = 2kg/m 
		Strength: 	225pN = 900N

		E = F/(Ae) = 900N / (1m^2 * 0.005) = 180000 N/m^2
-->



<!-- -  Download PB 2 -->
	
-  UI:	
	<!-- Setup https://github.com/hollowstrawberry/PolyConverter  -->
	<!-- - Setup file converters and parsers -->
	<!-- - Basic UI to draw level features (need custom one if I want to overlay the SIMP density mesh over it) -->
	- Add ability to draw SIMP density mesh over top of it

-  FEM Solver (use the PEniCSx library)
	-  Quad Mesh Construction:
		<!-- - Figure out how PolyEditor represents bridges and layouts internally (see layout_objects.py)  -->
		
		Should probably spawn quads first along the road with road strength and then spawn an entire grid of wood quads and just
		only connect to the road elements near the joint (b/c polybridge allows for cross over because the road is actually inbetween
		two copies of the wood.) **Would make for an interesting slide for simplifications**

		- Manually specify enter in road placements (maybe UI if you have time)
		- Load fixed points, vehicle information, obstacle locations, initial road placements
		- Calculate vehicle force snapshots 
		- Construct quad mesh object 

	-  Input: density field	
	-  Formulate stiffness matrix (the default element stiffness should be saved and reused for each element both here and in sensitivity analysis)
	-  Body force vector (self weight )

	- Apply BC (use penalty method for ease of programming SO LONG AS THERE ARE <10000 unknowns as specified by TB) and solve

	- FEM Convergence study
	- Patch test
	- Stiffness matrix and energy verification tests 
	- Verify against simple experimental benchmark / dataset


-  SIMP Optimizer
	(make sure it's reuseable enough for both stages even though they have different types of meshes and what not)

	- SIMP weight/cost convergence test

-  Construct truss system mesh 

-  2nd Optimization Stage:
	Honestly maybe switch to simulated annealing because it might be faster and can actually take max stress into 
	account for accepting a design.

-  Testing in Polybridge
	(Use polyeditor functions to write final level data back to polybride)

- SLIDES
	# DO SOME SLIDE PLANNING HERE AT SOME POINT




Extra / Future Work
- Simulated annealing fine tuning
- BESO
- Multiple materials
- Node-wall collisions supports