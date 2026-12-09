

Things to make decisions on:

- Other:
  - Running **simulated annealing** with perturbations = node sliding on the final mesh to narrow in on optimal design 
  - **No constrints placed on cost/volume** just hoping that the minimum achieved will be good enough
  - The polybridge engine doesn't use shear (and the 2nd stage doesn't at all since it's axial elements with no bending) but the truss system as a whole does so **I think shear is worth incorporating into the 1st stage so that it uses it to find a valid region**

- Linear FEM:
    See notes: ![alt text](<../figures/notes on linear FEM assumptions.png>)

- Environment:
  - **Not taking vehicle/vehicle, node/vehicle, obstacle collision into account** (obstacle collision will just define
  a valid region where elements can be/cross through and I'm choosing )
  - Node wall collision could be future work by allowing for nodes along at the boundary walls to to slide
-
- Mesh
    For the plate op, I don't believe that I need isoparametric elements because the quads will be axis aligned. For simplicity 
    and time constraints I'll use this but it can be added to future work and it still leaves h-refinement.
    **Using axis aligned 4 node quad elements with isometric parameterization for simplicity**

    For the truss op, I won't be worrying about convergence studies because I BELIEVE that the whole system is approximated with
    just linear elements which makes things easier. 

- Constitutive Equation Matrix
  (how we relate strain to stress)

  I'm thinking the **plane-stress model** makes more sense here. The plane-strain model acts like the plane is trapped between two plates
  which don't allow for z displacement (z strain) but allow for z stress with affects x and y stress. It can't handle incompressible 
  materials and doesn't really make sense for a strictly 2D system. Plane-stress on the other hand can handle incompressible (v=0.5) and
  it assumes that although it may deform in the z direction because of some v>0.5, it can be ignored because it doesn't cause any z stress
  (it doesn't hit a wall) so it never effects the x and y stresses.

  Not super sure what to set for poisson ratio tho... it shouldn't change how the optimization works (since E will be scaled by density and E
  is already a scalar for D matrix.) I'm reading that setting it to 1/2 can be problamatic even for plane-stress tho and that 0 or 0.3 is common
  and just make E super large. **v=0 probably makes more sense for this anyway since the results will be moved to a axial bar system afterwards** which
  will only have one direction dof...


- Polybridge physical quantities:
      Need to find how polybridge units relate to real life units
      

      https://poly-bridge-2.fandom.com/wiki/Units
        Speed and distance appear the same (the large grid in PB is meters and the small is 1/4 meters)
        **I'm thinking for the sake of this class I'll convert everything to metric units**
        1pg = 4kg
        1pN = 4N

      https://poly-bridge-2.fandom.com/wiki/Materials AND https://poly-bridge-2.fandom.com/wiki/Nodes
        Wood: 
          Weight: 0 pg/m (see notes on self weight and how I will assign wood the weight of a node)
          Strength: 200pN

        Road: 
          Weight: 0.5pg + 0.25pg/m
          Strength: 225pN

        Node: 0.25pg 

      How to calculate material properties of road/wood (and metal if doing multiple materials) if we only have their maximum force
        MAYBE just **set some super small fixed compliance that it will reach the max force** as and then calculate the Young's modulus and
        lame parameters from that. **That is, at those calculated parameters if you deflect that much you'll hit max force.** In game, the PB
        physics engine is, I believe, rigid body based and any bridge sagging is from joint rotation or parts breaking. If I get around to 
        adding multiple materials I think this fixed displacement would have to be the same for all of them. By setting the fixed deformation 
        small it will probably have very high E and v which I guess might cause some instability so I need to watch out for that. Maybe there
        is an argument to be made that you need these continuous stress components in order to do top-op BUT I wanted to use real values for 
        this class lol... that's the real reason although it's not super satisfying. 

      Not really sure what to set for Poisson ratio tho... maybe just make them incompressible (v=0.5)

- Validation, Verification, and Convergence Studies
    - Standalone FEM convergence study: 
        p-refinement sounds like a pain in the ass so h-refinement here we come. Choose one of the polybridge levels and either do the
        study with randomly initialized densities or the density values from some 

        can't really do convergence test on the truss elements because of a million fucking reasons (mainly time constraint) but MAKE SURE
        TO ACKNOWLEDGE THIS IS THE PRESENTATION AND REPORT

    - SIMP convergence study:
        Final weight/cost of the mesh should go down after consecutive iterations
        Could probably be done on both the plane op and truss op

    - Need to find out difference between validation and verification lol but I know one is code/math the other is that we are applying to 
    the right problem. 
        - Doing patch test (comparing against simple example with analytical solution)
        - Checking stiffness matrices for energy and consistency
        - Checking against experimental dataset/benchmark 

    - Testing bridges in Polybridge itself
        - Note error from representing dynamics and simplicities of polybridge engine



- Dealing with grayscale:
    SIMP penalization factors 
    
    Sensitivity smoothing
    
    Combine with simulated annealing in paper (see research doc)

    Find level set boundaries at the edn to get more clear boundaries OR just use the gray scale as a 
    probability of including truss nodes in the 2nd optimization stage.

- Determining vehicles forces and dynamics:
    **Will take snapshots of the vehicle motion across.** The first copycat video seems to estimate some dynamic amplifier to use across the board 
    while the 2nd estimates the forces over each frame by running a simulation and each snapshot only uses the forces from their point in time.
    Running a full sim is out of the question for how much time I have but I can probably take the **slope of the road and the weight/speed** of the
    vehicles to **calculate some sort of normal force** to apply at the different points.
    
    Combining sensitivities seems like it could also be tricky. If there is a moment of super high stress it can't just be ignored
    because all the other snapshots are small. Although I suppose each snapshot would have that probably as the stress would probably 
    be max whenever the car is driving directly over it so maybe just adding wouldn't actually be that bad. Maybe I could scale by the
    max vehicle force being applied at any given point:
      **Combining sense: adding is probably okay but it's worth some experimentation** 


- How to about self weight:
      - Could heuristic of a force on all nodes on an element proportional to the elements density and the shape functions will integrate it
      over the area of the element to get the force vectors. It will be constant between them tho so the weighted average from the shape functions
      will just be the constant value. That would probably be the easiest way to do it... not sure how accurate tho. I think that's what this paper
      does: https://tinyurl.com/wudppu7y **(i.e. distribute weight to nodes ) note that this will change the derivative calc for sensitivity**

      - This paper points out that SIMP w/ self weight can really struggle with intermediate values and that increasing the penalization factor
      can over-thin the model (they call it parasitic lmao): https://ieeexplore.ieee.org/stamp/stamp.jsp?tp=&arnumber=11517623
            It seems their idea is alter the density to stiffness curve I think (although it uses MMA)
            Same with this paper: https://arxiv.org/pdf/2111.13875

      - I think I can cross the bridge of gray problems when I get there, and remember that this is not the final bridge. It's just meant to 
      find a promising domain for the 2nd optimization stage where the edges will be introduced. If I'm still getting hit with gray problems
      in the final design I could reconsider but **I don't think it's worth worrying about rn.**


      - **Also, in PB aside from roads only nodes have weight**. However, doing this for SIMP probably wouldn't work well since void regions would
      still be pulling down with all of that weight. For the plate op maybe I could just make the elements weight a 1/4 of the node weight so that they combine to the full weight when they're all there but that's not going to be constant at the boundaries and it sure as hell aint going to be constant for the truss-op. 
          - It would be nice to have the applied force be constant so long as at least one of the surrounding elements is above some threshold but that doesn't sound very continuous so maybe the sensitivity wouldn't work. It would make calculating the sensitivity a little harder I think... *Maybe for plane-op I could just use that heuristic of each element weighting about the same* as a node because the number of full elements in plane-op will probably scale similarly to the number of nodes and be applied in roughly the same locations
          - For the truss-op though... maybe that's why that one self-weight paper used heavyside functions. It maye just be a non-issue and because if it's optimizing assuming that all edges have weight then it will ideally optimize for a stronger bridger. It kind of gives us a conservative estimate for how stiff it needs to be to survive real polybridge, **i.e. the bridge will never be taking on more self weight than this estimate:**
              Otherwise, there might be someway to combine smooth heaviside with smooth max so that if at least one element connected to a node is above some threshold it has a downward force and it has none if none of the elements are above the threshold:
                  https://en.wikipedia.org/wiki/Smooth_maximum
                  https://en.wikipedia.org/wiki/Heaviside_step_function

      


- Plate Op -> truss Op    OR    Just truss op
      **Plate op -> truss op BC**
        1. I need to demonstrate convergence (private reason lmao)
        2. There would be way too many edge elements if I just started with that (for the 28x10 meter bridge in my PA2 submission on the default grid there would be 28*4 * 10*4 nodes with wood range of 8 that's ~ 3*64=192 (lower bound) edges connecting (except for boundaries) which in total is ~850000, with boundary nodes having less edges and accounting for duplicates I estimate ~300000 then add the longer elements that are allowed you be metal and you are boned...) script I made is saying 242985 which I don't want to have to worry about rn lmao. That would be a good metric to add to the report and presentation.
        3. I can cut the project short if I don't get the truss part done and just turn the project into a non-polybridge top-op project

      4. I need to go back to some old notes regarding the plate op -> I think I can **force mesh to only connect to the road at the nodes** by editing the connections in the mesh. Also to have the road elements have fixed density at those points.

        5. Maybe give more weight to the stress of the road elements or add an additional compliance constraints on the road nodes (although that
        would mean I need to use MMA since I think OC can only handle a single constraint unless I couple them...)

        Maybe for the 2nd state I could even switch over to simulated annealing (although tbh that might honestly just be ripping the idea from
      the video) --> MAYBE INSTEAD, **after the 2nd optimization stage I could run simulated annealing with just node positions** (not editing topology or changing materials just node positions too see if I can find a better solution not limited by the grid positions of the elements.)

      **Also remember that we should be targetting some stress less than the actual full amount**

      **Also talk about how the first pass is including shear forces because it will eventually be turns in a truss where although individual members don't encounter shear the bridge as an entirety pretty much simulates shear so for calculating a valid region to place those edges it seems reasonable**

- SIMP    OR    BESO    OR RAMP
      <!-- **SIMP** since that has been my plan since the beginning **(and honestly I could probably try out both)** -->
      Can add BESO to future works section
      Could be explained by that is what the inspiration paper I found uses it.  
      SIMP would also allow for implementing MMA later
      More convergence gaurantees being it's continuous

      OR maybe use BESO for the discrete one since the first pass will just be generating a field of where to put 
      nodes in the truss op step.

      **Changing to RAMP since it allows for easier self weight**

- Min compliance w/ vol/cost constraints    OR    Min cost/vol w/ stress constraint
    - We don't know what volume we'll need in order to have all elements be below their max stress 

- Wood & Metal    OR    Just wood     OR     (depending on decision #1) using one material for plate op and two for the truss op
    - Doing **single material** for the first would make things much easier
    - Multiple materials will be a **bonus challenge in the descrete step**

- Language and framework
    - Python, pygame, taichi (familiarity), FEniCS

- MMA or OC
      Simplicity lmao
      **OC** b/c that's what this paper uses: https://www.ijsmdo.org/articles/smdo/pdf/2019/01/smdo180018.pdf and it seems much simpler for now







1. Theory
   1. Assumptions being made
      1. Types of forces, only small deformation, elements only deform / add response force in certain directions relative to the element
      2. That we are optimizing for a design that wont break at all (keep compliance for each component above material limits)
      3. Which polybridge features we will be considering and which we wont
      4. ETC.... IT WILL NEED TO INCLUDE ALL ASSUMPTIONS
      5. The fact that polybridge is 2.5D visually and the design is copied on the other side but physically it's only on one side so we don't consider the bending stuff.
   
   2. Diffeq
      1. Derive 2D solid mech governing eq -> 2d Linear elasticity is chapter 9
      2. Put governing eq and boundary conditions into weak form
   
   3. Geometry
      1. Justify domain dimensions, element + shape functions types, refinement strategy, talking about what makes it convergence possible (continuety and completeness)
      2. Explain different boundary conditions & obstacles seen in polybridge and how they apply to the mesh and how the user will have to select them (e.g. fixed points, road density, boats)
      3. Material properties and breaking limits
   
   4. SIMP
      1. Formalize how it works, deciding on Optimality criteria or Method of moving asymptotes
      2. Handling self weight
      3. Handling variable force
      4. Handling multiple materials
      5. Handling material breaking limits (can we just change our objective function to have barrier when it gets too close? idfk)
   
   5. Density field to mesh
      1. Decide on automatic or manual process?
      2. Need to construct mesh based on density field and materials
      3. Dealing with curved / organic looking supports
      4. Dealing with long supports that are longer than the max length of the materials in polybridge (maybe paste prefabs that won't twist or something)
      5. Tuning total allowed weight s.t. the design actually has triangles

   6. Verification and Validiation Theory
      1. Learn how the convergence studies work when you don't have a true solutions
      2. Find a analytical solution to a simple case
      3. Final an eastablished benchmark for bending metal bars that we can verify against
   

2. Implementation
   1. Doing all ts in c++ sounds like a big pain in the ass given how much time I have. Although maybe I could come back later and do it. For now I'll stick to **Python and use Taichi for acceleration of FEM and SIMP**
   2. I'd be nice to have a UI to allow for easier mesh creation: drawing domain bounding box, setting boundary fixed boundary conditions, draw obstacles, set road path. Using a game engine sounds annoying since I would have to learn more than I'm signing up for so maybe a python library would be better.**Taichi has it's own GUI which could work but I'm not too sure how extensive it is.** There are other gui-focused libraries tho that may be better. Seems like taichi has the capabilities tho and this is a smaller part of the project that can be done manually at the start I think. 
      1. They need to be able to draw bounding box for domain, mark boundary conditions, draw road, 


3. Validation & Verification
   1. Getting the designs back into polybridge easily for testing and see if the models actually hold up to the heat.
   2. Each of the folling a specified tests from the rubric for the FEM solver, it shouldn't be a part of a SIMP loop
      1. **Convergence study**:
         1. "Convergence  study  using  at  least  three  meshes  and  a  clearly  defined  response  quantity,  with  an assessment  of  whether  convergence  has  been  achieved  (10). "
         2. So the statement from the rubric above is more focused on the FEM solver itself. Keep on refining the mesh and the displacements should approach some asymptote --> need to read up on how to do that
      2. "**Quantitative  comparison**  with  an  analytical  solution  or  established  benchmark"
      3. **Physical consistency check** by making sure everything is balanced, stiffness matrices look right (both global and local)
   3. SIMP Convergence study, not sure how many experimental or analytic solutions to topology optimization but just verifying that compliance is being minimized should be good enough


4. Report
   1.  Introduction 
   2.  Geometry 
   3.  Material  Properties 
   4.  Boundary  Conditions  and  Loading 
   5.  Mesh  and  Analysis  Details 
   6.  Verification  (and/or)  Validation
   7.  Results
   8.  Discussion
   9.  Conclusion



















Maybe going back to the continuous one wasn't such a bad idea. The guy online found that it still gave good results and we can actually do a convergence study with this one... But for his project made the final design from the non-truss top-op into a bridge design BY HAND and then plugged that design into a discrete optimization algorithm which basically did simulated annealing where the perturbations moved around nodes, changed material, etc. etc. the cost optimization happened in that second step while the first just looked for strong bridge designs. Maybe I could something similar. I don't just want to take that idea tho since that is what this mf did to me :| Maybe instead I could spawn in the grid of edges after this and only keep edges that lie in those density fields and then run another optimization problem with the reduced mesh. It would be a larger initial time investment tho. BUT, I could just retcon the project to be about that and make turning it into the truss elements a later project... but it fixes the main issue I was having with trying to somehow incorporate a convergence study into the linear elements even though that doesn't really apply here... --> MAKE SURE TO CITE THE VIDEOS (mention that they came out after I had already thought about doing this, I don't care about credit just that I'm not stealing shit). Also in the video it appears he uses SIMP and BESO with compliance optimization at the end of the day which I should just go ahead and try since I already know how to do that.

I feel like I also need to make a decision about whether or not I care about money. Although reducing total volume is pretty much doing that. I also need to stop beating around the bush with how I'm going to get the material values / units for the materials considering they only give

Interesting note about BESO vs SIMP: the smoothing step in SIMP is to avoid checkboarding while in BESO it allows sensitivity to spread from high importance elements to neighbors that may be void so it allows for expansion.


I wonder if minimizing stress of elements would be better than minimizing compliance. I'm sure compliance is a decent metric for the overall stress of the system because of the essential boundary conditions but if you edges moves by the same amount the stress between them would be zero but the compliance would 
be high so the solver wouldn't like that solution.

There seems to be methods to deal with this but you need to be careful with low density elements creating super high stress areas so they use a relaxation algorithm that prevents the stresses from blowing up. Otherwise the optimization would be super opposed to removing material, even if it doesn't provide much structural integrity because lowering density to near zero creates super high stress... I think. But I also don't know if Polybridge actually considers stress directly. For simplicity I think it will give a good enough metric... but there is also this good paper giving a complicated way of doing it in 3d that even has a optimization constraints of max stress of each element. https://www.ijsmdo.org/articles/smdo/pdf/2019/01/smdo180018.pdf

It minimizes the weight of the structure while still having element stress under the limit of it's material. But for simplicity I'm going to push that to future works. Now it's got me thinking about the problems with different materials. On the Polybridge wiki they only listed under what min force each material will snap under, not the actual stiffness values of each material... as it turns out Polybridge 1 (although 2 does it the 'right' way) uses infinitely stiff elements + joint solvers and just snaps elements based axial forces applied to those joints. I still need to use FEM to simulate this tho since it's a fucking FEM class... but I really don't feel like buying PB2 right now (maybe in future works). I think it will give a good enough estimate tho. Maybe I can calculate an estimated stiffness value for each material give some fixed tiny displacement that causes those max forces and density values interpolate between air, wood, metal (road is fixed and not considered in optimization) and then use SIMP to calculate the variable young moduluses.

Maybe I could just go and try both... either way I need to figure out the FEM step in order. I'm also not sure if I will need to run sensitivity smoothing given the strange connections that my mesh has. I'm not sure what checkboarding would even look like here...

Coen asked how I would be doing convergence testing. Increasing element degree would be possible but I'm not sure if you could do h-refinement wouldn't the tiny sub-elements buckle under the weight of the edge? Also, h or p refinement really actually increase the accuracy. The elements will have uniform Young mods (at least per FEM run). Could increasing the density of elements in domain (increasing grid solution count as h-refinement? That doesn't seems likely since that's just making the support more rigid and adding more forces, it's not actually the same problem). I'm reading that the intermediate loads along the roads (from car wheels) will actually make a difference as well as the weight of the objects themselves... but maybe that would only need to be done for the roadsa that the vehicles are in contact with. Or honestly, maybe the convergence study could just be used to show that it is in fact converged by showing how the results don't change as you increase the degree.

A video of a very similar project talks about calculating a dynamic amplicatino factor to deal with the fact that approximating the car driving accross the bridge as a bunch of static snapshots doesn't account for the movement of the vehicles. They can bounce, jump, drive at different speeds, the curve of the road matters... not sure how they did it but I'd be good to look into. Maybe just apply a set large multiplier and/or just try and calculate normal force along road assuming that iit's always on the road (which it isn't in reality so you'll really need that). 

Comparing to that video, they use PB3, although they don't say it explicitly I believe they use simulated annealing with the perterbations being things like small node displacement, swapping wood for metal, shifting road nodes, delete a member, add a member, etc. It seems pretty dependent on initial state. It also does the snapshot along the road thing. It minimizes cost while keeping under load and targets 80% max utilization (froce / max allowed load). It doesn't address how the 


Also it turns out you can't have wood and metal connecting the same two nodes so I'll have to make it so that edges shorter than wood max length can be multi
material and we'll have to interpolate the densities.

As it stands, there is no gaurantee the model will prevent objects from breaking but we can maybe add an additional term to the objective function that penalizes strain / forces over the limit. Q: why not just use that as the only objective function... the paper has an interesting idea, minimizing volume while under stress constraints. Here's we aren't really trying to minimize compliance like in HW3, we are trying to minimize cost (a simple function, I think, of density) while under the constraints of compliance. We don't really have a max material limit (instead b/c we are minimizing cost it should just hopefully be under budget, but that is a concern...)

WILL NEED TO CHANGE ABSTRACT IF WE CHANGE THIS SCHEMA! IT SAYS WEIGHT TO STRENGTH RATIO!!!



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