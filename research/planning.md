RANDOM IDEAS:
- For roads my idea was to simply lock in a line of density that SIMP wasn't allowed to change during optimization, but that doesn't quite fix the problem of any edges that it generates being placed willy nilly along the road. Maybe you could wrap the road in a **super thin layer of 0 (or near zero) density** that it isn't allowed change **EXCEPT NEAR WHERE THE NODES ARE**. My thinking is that this might prevent the edges from connecting there at all.
    - **Alternatively, just edit the mesh to no longer have connectivity between the fixed density region at the surrounding region.**
    - Not sure which would be better. The zero density method might still place material right up to the thin nearly-0 layer because perhaps that is just artificially extending the length of the spring and so even though the density is zero, as soon as compliance stretches it past the width of the nonzero field it would start to bend still (because they're still connected) and so could still technically support it there.
    - **So I think deleting the connections there would be better,** same with the obstacle method, setting the density to zero means it might still rely on them being connected even with E=0
      - **And for the obstacles it might be better to add another constraint that prevents the boundary of the cutout from entering into that region.** It would be an inequality constraint, but perhaps soft constraints could be used. But I feel like unless you're cutting it real close to the obstacles path, just minimizing compliance will do the trick
  
- On the topic of soft constraints, it does minimize total compliance in some sense but I also need to not have the compliance be over the material limit for any of the individual elements.






Major Parts:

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
