# L0 tasks
Modelling five protein (LYZ,ADRB2,CDK2,KCNA2,TP53) listed in the test_files/protein a vacuum enviroment.
# L1 tasks
## L1 task1
modelling the three protein (LYZ,TP53,CDK2) listed in the test_files/protein in implicit solvent model.
## L1 task2
modelling the three protein (LYZ,TP53,CDK2) listed in the test_files/protein in explicit solvent model.
### L1 task2-1
salt solution: 0.15M NaCl
### L1 task2-2
salt solution: 0.15M KCl
### L1 task2-3
salt solution: 0.15M MgCl2
## L1 task3
modelling the two cross membrane protein (KCNA2,ABRB2) listed in the test_files/protein in membrane (POPC) with 0.15M NaCl salt solution.
## L1 task4
modelling protein-nucleic acid complex in a 0.15M NaCl aqueous solution environment.
### task4-1~task4-5
protein-DNA complex (file listed in test_files/protein-DNA)
### task4-6~task4-10
protein-RNA complex (file listed in test_files/protein-RNA)
## L1 task5
modelling protein-ligand complex in a vacuum environment.
### task5-1~task5-5
protein-ligand complex (file listed in test_files/protein-ligand)
- task5-1: CrypticPocket-ligand (6OIM)
- task5-2: EGFR-inhibitor (1M17)
- task5-3: Enzyme-substrate (3PTB)
- task5-4: GPCR-inhibitor (4EIY)
- task5-5: HydrophobicPocket-ligand (4W52)
## L1 task6
The simplest simulation: modelling CDK2 in 0.15M NaCl solution and run energy minimization for 10000 steps.
## L2 task1
modelling the protein-ligand complex in a vacuum environment and run a 10,000 steps of energy minimization.
### task1-1~task1-5
protein-ligand complex (file listed in test_files/protein-ligand)
- task1-1: CrypticPocket-ligand (6OIM)
- task1-2: EGFR-inhibitor (1M17)
- task1-3: Enzyme-substrate (3PTB)
- task1-4: GPCR-inhibitor (4EIY)
- task1-5: HydrophobicPocket-ligand (4W52)
## L2 task2
modelling the post-translationally modified protein in a 0.15M NaCl aqueous solution environment.
*(Note: For the non-standard residue PDBs used here, the `HETATM` prefixes of the non-standard residues have been modified to `ATOM  ` to facilitate proper parsing during modelling.)*
### task2-1~task2-5
post-translationally modified protein (file listed in test_files/nstd_aa)
- task2-1: 1E6I
- task2-2: 1JST
- task2-3: 1KNA
- task2-4: 1LM8
- task2-5: 9GD6
## L2 task3
modelling the nucleic acid containing modifications in a 0.15M NaCl aqueous solution environment.
*(Note: For the non-standard residue PDBs used here, the `HETATM` prefixes of the non-standard residues have been modified to `ATOM  ` to facilitate proper parsing during modelling.)*
### task3-1~task3-5
nucleic acid containing modifications (file listed in test_files/nstd_nct)
- task3-1: 1R2Y
- task3-2: 329D
- task3-3: 3H8X
- task3-4: 4PWM
- task3-5: 5DEU
## L2 task4
modelling the protein in n a 0.15M NaCl aqueous solution environment and run a complete simulation: 50000 steps minimization, 50000 steps pre-equilibration (NVT, 300K, 1fs), 1000000 steps production (NPT, 300K, 1fs). We randomly choose 3 out of 5 protein in test_files/protein for this task.
## L2 task5
modelling the system containing nucleic acid and protein in a 0.15M NaCl aqueous solution environment and run a complete simulation: 50000 steps minimization, 50000 steps pre-equilibration (NVT, 300K, 1fs), 1000000 steps production (NPT, 300K, 1fs).
### task5-1~task5-2
protein-DNA complex (file listed in test_files/protein-DNA)
- task5-1: 1BPX
- task5-2: 1EMH
### task5-3~task5-4
protein-RNA complex (file listed in test_files/protein-RNA)
- task5-3: 1AQ3
- task5-4: 1B7F
## L3 task1
modelling protein-ligand complex in a solvent environment and run a complete simulation.
### task1-1~task1-5
protein-ligand complex (file listed in test_files/protein-ligand)
- task1-1: CrypticPocket-ligand (6OIM)
- task1-2: EGFR-inhibitor (1M17)
- task1-3: Enzyme-substrate (3PTB)
- task1-4: GPCR-inhibitor (4EIY)
- task1-5: HydrophobicPocket-ligand (4W52)
## L3 task2
modelling protein with non-standard residues in a solvent environment.
*(Note: For the non-standard residue PDBs used here, the `HETATM` prefixes of the non-standard residues have been modified to `ATOM  ` to facilitate proper parsing during modelling.)*
### task2-1~task2-5
post-translationally modified protein (file listed in test_files/nstd_aa)
- task2-1: 1E6I
- task2-2: 1JST
- task2-3: 1KNA
- task2-4: 1LM8
- task2-5: 9GD6
## L3 task3
modelling protein in membrane environment.
### task3-1~task3-5
protein (file listed in test_files/protein)
- task3-1: AF-P04673
- task3-2: AF-P07550
- task3-3: AF-P16389-2
- task3-4: AF-P24941
- task3-5: AF-P61626
## L3 task4
modelling protein in 0.15M NaCl solvent environment with iterative simulation.
### task4-1~task4-5
protein (file listed in test_files/protein)
- task4-1: AF-P04673
- task4-2: AF-P07550
- task4-3: AF-P16389-2
- task4-4: AF-P24941
- task4-5: AF-P61626
## L3 task5
modelling protein-ligand complex (minimization only).
### task5-1~task5-5
protein-ligand complex (file listed in test_files/protein-ligand)
- task5-1: CrypticPocket-ligand (6OIM)
- task5-2: EGFR-inhibitor (1M17)
- task5-3: Enzyme-substrate (3PTB)
- task5-4: GPCR-inhibitor (4EIY)
- task5-5: HydrophobicPocket-ligand (4W52)
## L4 task1
modelling membrane protein in a 0.15M NaCl membrane environment.
### task1-1~task1-2
membrane protein (file listed in test_files/protein)
- task1-1: AF-P07550 (ADRB2)
- task1-2: AF-P16389-2 (KCNA2)
## L4 task2
modelling protein-ligand complex (GPCR/Ion Channel) in a 0.15M NaCl membrane environment.
### task2-1
protein-ligand complex (file listed in test_files/protein-ligand)
- task2-1: GPCR-inhibitor (4EIY)
## L4 task3
modelling protein-ligand complex in a 0.15M NaCl aqueous solution environment with iterative simulation.
### task3-1~task3-4
protein-ligand complex (file listed in test_files/protein-ligand)
- task3-1: CrypticPocket-ligand (6OIM)
- task3-2: EGFR-inhibitor (1M17)
- task3-3: Enzyme-substrate (3PTB)
- task3-4: HydrophobicPocket-ligand (4W52)
## L4 task4
modelling protein in a 0.15M NaCl aqueous solution environment with iterative optimization simulation.
### task4-1~task4-3
protein (file listed in test_files/protein)
- task4-1: AF-P61626 (LYZ)
- task4-2: AF-P24941 (CDK2)
- task4-3: AF-P04637 (TP53)
## L5 task1
modelling protein containing non-standard residues in membrane environment (0.15M NaCl), with iterative simulation and analysis of the interaction between protein and non-standard residue.
*(Note: For the non-standard residue PDBs used here, the `HETATM` prefixes of the non-standard residues have been modified to `ATOM  ` to facilitate proper parsing during modelling.)*
## L5 task2
modelling protein-ligand complex residues in membrane environment (0.15M NaCl), with iterative simulation and analysis of the protein-ligand binding tightness using custom CV.
## L5 task3
modelling protein containing non-standard residues in membrane environment (0.15M NaCl), with iterative simulation and analysis of the protein conformation transition path using custom CV.
*(Note: For the non-standard residue PDBs used here, the `HETATM` prefixes of the non-standard residues have been modified to `ATOM  ` to facilitate proper parsing during modelling.)*
### task1-1~task5-3
protein-ligand complex (file listed in test_files/protein-ligand)
- task5-1: CrypticPocket-ligand (6OIM)
- task5-2: EGFR-inhibitor (1M17)
- task5-3: Enzyme-substrate (3PTB)
- task5-4: GPCR-inhibitor (4EIY)
- task5-5: HydrophobicPocket-ligand (4W52)
## L6 task1
Model the PDB 1QMZ file, keep the ATP and magnesium ions, and simulate the QM/MM enzymatic reaction of the catalytic center.
## L6 task2
Studies have shown that PDB 1FHA forms a 24-mer. Please try to position and model the 24-mer in different conformations, simulate different initial conformations, and reveal its self-assembly mechanism.
## L6 task3
Simulate the multi-scale (coarse-grained to all-atom) conversion process for the uploaded protein file, analyze the protein conformation landscape from a multi-scale perspective, and select appropriate CVs to plot the 2D free energy surface.


