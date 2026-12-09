# Solving Polybridge with SIMP Topology Optimization
### *Ryan O’Mullan, University of Utah, Kahlert School of Computing*

Polybridge is a physics-based puzzle game made by Dry Cactus Games where you are tasked with building 2D bridges for vehicles to cross over a river. You connect roads and supports as nodes in edges in a graph-like structure anchored to any of the fixed boundary points available in each level, usually at both banks. The goal is to for your bridge to hold up under the weight of the crossing vehicles while adhereing to certain restrictions like compliance and cost. Solid Isotropic Material with Penalisation (SIMP) is a topology optimization method in which you attempt to optimize the density of material across an existing object to reduce total weight while keeping compliance under an acceptable limit. This is typically done with repeated iterations of Finite Element Analysis (FEA) to determine displacement under load followed by sensitivity analysis to determine how to best redistribute material. The aim of this project is to use 2D SIMP to generate working bridges for a variety of simple Polybridge levels.

### Introduction

In Polybridge, you connect a variety of materials such as road, wood, and metal together in a nodes and edges fashion. The edges represent axial beams of material with specific preset properties and the nodes represent pin connection points between those edges that allow for free rotation. That is, all bridges in Polybridge are trusses. The game's physics are extremely simplified in order for the simulations to run in real time and to allow for unrealistic bridge designs (e.g. loop-de-loops). This leads to some [oddities](https://steamcommunity.com/app/367450/discussions/0/483366528923135119/?l=hungarian) in the engine that will need to be taken into consideration when designing the SIMP solver. Most important is that the beams are simulated as 1D axial elements that experience to shear or bending stress and that they shatter instantaneously apon reaching their maximum stress. The specifics of these oddities will be addressed in more detail in the later sections.

[2 PHOTOS OF SAME POLYBRIDGE LEVEL WITH CAR DRIVING OVER, ONE BRIDGE IS HELD UP, ONE BRIDGE HAS BROKEN AND THE CAR IS FALLING INTO THE RIVER TO SHOW A SUCCESSFUL AND A FAILING LEVEL.]

Simple Polybridge levels are defined by four main factors: anchor points, obstacles, vehicles, and budget. Anchor points are fixed essential boundary points from which bridges are built from. These are typically placed at both banks of the river but intermediate points along the river are common to allow for the constructions of support pillers. Obstacles are defined as 2D regions of the building space which will be destroyed shortly after starting the simulation by a boat coming down the river through that region. None of the vehicles in the game which cross the river can outrun these obstacles so they are effectivity no build zones. These vehicles come in a variety of numbers, weight, speed, size, and destination, all of which change the dynamics of the level. Last but not least is budget. Each available material has a cost per length associated with it and the total cost of your bridge must be below budget in order to beat the level. 

[PHOTO OF BRIDGE EDITOR SHOWING AND LABELING ALL OF THE FOUR MAIN FACTORS OUTLINED ABOVE, INCLUDE ONE WITH MULTIPLE VEHICLES
GOING TO DIFFERENT POINTS]

Of the four level factors, anchor points, obstacles, and vehicles are primarly FEM considerations: affecting boundary conditions, mesh shape, and applied forces respectively. Budget, on the other hand, is a SIMP consideration. You can imagine the SIMP method as first creating a large block of material that you then carve your ideal bridge from by removing the ‘least useful’ material. 

In this case, 'least useful' is the compliance of the model. 

As such, the initial block of material needs to be at least as large as the smallest possible bridge capable of crossing the river. If it were smaller, there is no bridge you could carve from it that would reach both ends. More formally, the domain must contain all fixed boundary points as well as provide ample space in any region where it might be reasonable to put more material.



### Model 

> Specifics on the polybridge physics engine such as the nodes being able to rotate freely, no self collision except roods, etc.


> Geometry, Materials, Boundary conditions, meshing, element degrees, why axial elements work here

> Applied loads: 
>   self load (only nodes have weight but the length affects it) 
>   force applied by cars 	(leave most SIMP explanation till later but just explain how to get normal force based on
>							weights and speed of vehicles and curve of road)


_______
For example, in this example polybridge level below, you are trying to build a bridge to support the bus labeled ‘A’ on the left to the flat labeled ‘A’ on the right. The four red nodes at either end of the river on the stone in the middle of the river are fixed boundary points from which you must build your bridge. Polybridge uses meters as its standard units and each grid cell in the background is a single meter. The green lines indicate how far apart the fixed nodes are and as such the domain, the red box, must contain all four red points as well as provide room on the top to possibly build triangle supports above the road as seen in this example bridge.

![alt text](<figures/example PB level.png>)

https://steamcommunity.com/sharedfiles/filedetails/?id=1238663408





### Finite Element Method

> Explanation, why linear fem is applicable here, asssumptions...

#### Governing Equations

#### Shape Functions

#### Verification and Validation

> Convergence study, patch test, energy consistency, 


### SIMP

> Explanation, formulation, FEM steps, sensitivity analysis

> Design constraints (weight, cost)

> Self weight 


### 


### Acknowledgements

> Talk about the FERs videos that came out as I was working on this and how it changed the project

> Talk about heavy AI usage

### Future Work

Beyond polybridge (e.g. 'although it's been fitted to the Polybridge model, it has wider applications in...')

Stress-based optimization and enforcing all stresses be under yield strength
Ropes and cables
Multiple phase bridges (joints and hydrolics)
Dynamic SIMP to allow for more accurate time dependent forces
Polybridge 2 and 3

Continuum materials