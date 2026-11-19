## Solving Polybridge with SIMP Topology Optimization
### *Ryan O’Mullan, University of Utah, Kahlert School of Computing*

Polybridge is a physics-based puzzle game made by Dry Cactus Games where you are tasked with building 2D bridges for vehicles to cross a river. In the game, you connect roads and beams to each other and to fixed boundary points usually at both banks, often having to avoid obstacles like rocks, boats, and planes, with the goal of designing a bridge that will allow the vehicles to cross without breaking under the weight of the vehicles. Solid Isotropic Material with Penalisation (SIMP) is a topology optimization method in which you attempt to optimize the density across an existing object to reduce total weight while still keeping compliance under an acceptable limit. This is typically done with repeated iterations of Finite Element Analysis (FEA) to determine displacement under load followed by sensitivity analysis to determine how to best redistribute material. The aim of this project is to design a 2D SIMP program that can be used to design the optimal bridge for simple Polybridge levels.

You can imagine the SIMP method as first creating a large block of material that you then carve your ideal bridge from by removing the ‘least useful’ material. As such, the initial block of material needs to be at least as large as the smallest possible bridge capable of crossing the river. If it were smaller, there is no bridge you could carve from it that would reach both ends. More formally, the domain must contain all fixed boundary points as well as provide ample space in any region where it might be reasonable to put more material.

For example, in this example polybridge level below, you are trying to build a bridge to support the bus labeled ‘A’ on the left to the flat labeled ‘A’ on the right. The four red nodes at either end of the river on the stone in the middle of the river are fixed boundary points from which you must build your bridge. Polybridge uses meters as its standard units and each grid cell in the background is a single meter. The green lines indicate how far apart the fixed nodes are and as such the domain, the red box, must contain all four red points as well as provide room on the top to possibly build triangle supports above the road as seen in this example bridge.

![alt text](image.png)

https://steamcommunity.com/sharedfiles/filedetails/?id=1238663408


SIMP, however, works with a continuous density field, not a discrete map of nodes and edges like Polybridge. As such, the domain will be broken into a grid of 4 node rectangular elements that will be created by a user manually entering in the desired bridge dimensions. Rectangular elements are used because they can easily fill the rectangular domain without any triangle elements, and are more accurate than 3 node triangle elements. Next the user will specify fixed boundary nodes, adjusting the rectangular elements to ensure the nodes exactly match the level. Finally, because bridges must contain a road in order for the vehicles to cross, the user will draw a line representing the road near which the SIMP algorithm will keep constant density to represent a constant part of the design.

In most cases, like the example image below for a 2D cantilever, SIMP produces triangle shaped density fields. This will allow the algorithm to find a design in the space of Polybridge bridges that closely matches the final density field. There are a variety of different method for creating meshes from density fields and I’m still figuring out which one to use.

![alt text](image-1.png)

https://comet-fenics.readthedocs.io/en/latest/demo/topology_optimization/simp_topology_optimization.html






