-  TB Chpt 9 proper readthrough

-  Formulate the optimization problem
	Read through: https://www.ijsmdo.org/articles/smdo/pdf/2019/01/smdo180018.pdf (or find the 2D versions they're refering to)

-  Calculate and finalize PB material coefficients

<!-- -  Download PB 2 -->
	
-  UI:	
	<!-- Setup https://github.com/hollowstrawberry/PolyConverter  -->
	<!-- - Setup file converters and parsers -->
	<!-- - Basic UI to draw level features (need custom one if I want to overlay the SIMP density mesh over it) -->
	- Add ability to draw SIMP density mesh over top of it

-  Quad Mesh Construction:
	<!-- - Figure out how PolyEditor represents bridges and layouts internally (see layout_objects.py)  -->
	- Manually specify enter in road placements (maybe UI if you have time)
	- Load fixed points, vehicle information, obstacle locations, initial road placements
	- Calculate vehicle force snapshots 
	- Construct quad mesh object 


-  FEM Solver (use the PEniCSx library)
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

-  2nd Optimization Stage

-  Testing in Polybridge
	(Use polyeditor functions to write final level data back to polybride)

- SLIDES
	# DO SOME SLIDE PLANNING HERE AT SOME POINT




Extra / Future Work
- Simulated annealing fine tuning
- BESO
- Multiple materials
- Node-wall collisions supports