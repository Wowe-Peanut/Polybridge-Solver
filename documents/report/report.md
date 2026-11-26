# Solving Polybridge with SIMP Topology Optimization
### *Ryan O’Mullan, University of Utah, Kahlert School of Computing*

Polybridge is a physics-based puzzle game made by Dry Cactus Games where you are tasked with building 2D bridges for vehicles to cross a river. In the game, you connect roads and beams to each other and to fixed boundary points usually at both banks, often having to avoid obstacles like rocks, boats, and planes, with the goal of designing a bridge that will allow the vehicles to cross without breaking under the weight of the vehicles. Solid Isotropic Material with Penalisation (SIMP) is a topology optimization method in which you attempt to optimize the density across an existing object to reduce total weight while still keeping compliance under an acceptable limit. This is typically done with repeated iterations of Finite Element Analysis (FEA) to determine displacement under load followed by sensitivity analysis to determine how to best redistribute material. The aim of this project is to use 2D SIMP to generate working bridges for a variety of simple Polybridge levels.

### Introduction

> Polybridge works by... 

> It has these materials...

> Assumptions...

You can imagine the SIMP method as first creating a large block of material that you then carve your ideal bridge from by removing the ‘least useful’ material. As such, the initial block of material needs to be at least as large as the smallest possible bridge capable of crossing the river. If it were smaller, there is no bridge you could carve from it that would reach both ends. More formally, the domain must contain all fixed boundary points as well as provide ample space in any region where it might be reasonable to put more material.



### Model 

> Geometry, Materials, Boundary conditions, meshing, element degrees, why axial elements work here

> Applied loads: 
>   self load (only nodes have weight but the length affects it) 
>   force applied by cars 	(leave most SIMP explanation till later but just explain how to get normal force based on
>							weights and speed of vehicles and curve of road)


For example, in this example polybridge level below, you are trying to build a bridge to support the bus labeled ‘A’ on the left to the flat labeled ‘A’ on the right. The four red nodes at either end of the river on the stone in the middle of the river are fixed boundary points from which you must build your bridge. Polybridge uses meters as its standard units and each grid cell in the background is a single meter. The green lines indicate how far apart the fixed nodes are and as such the domain, the red box, must contain all four red points as well as provide room on the top to possibly build triangle supports above the road as seen in this example bridge.

![alt text](image.png)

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

