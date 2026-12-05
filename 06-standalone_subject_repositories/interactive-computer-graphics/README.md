# Interactive Computer Graphics

CS5012 lab programs, lecture material, and study notes for interactive computer graphics. The programs use C++ with OpenGL and FreeGLUT.

## Course materials

| Section | Contents |
| --- | --- |
| [Labs](labs/) | Ten labs covering drawing, transformations, clipping, and curves |
| [Assignment 1](assignments/assignment-01/) | Problem sheet, five C++ programs, and output screenshots |
| [Lectures](lectures/) | Slides and handwritten handouts numbered in reading order |
| [Study notes](study-notes/) | Hinglish walkthroughs, mid-semester revision, and a textbook practice guide |

## Labs

| Lab | Topic |
| --- | --- |
| [01](labs/lab-01/) | Interactive house and DDA line drawing |
| [02](labs/lab-02/) | Midpoint circles in traffic and street scenes |
| [03](labs/lab-03/) | Triangle reflection about a line |
| [04](labs/lab-04/) | Midpoint ellipse drawing |
| [05](labs/lab-05/) | Bresenham circle drawing |
| [06](labs/lab-06/) | 3D cuboid rotation about a reference axis |
| [07](labs/lab-07/) | Cohen–Sutherland line clipping |
| [08](labs/lab-08/) | Liang–Barsky line clipping |
| [09](labs/lab-09/) | Sutherland–Hodgman polygon clipping |
| [10](labs/lab-10/) | Cubic Bézier curve |

## Build and run on Windows

Open the MSYS2 **MINGW64** shell and install GCC and FreeGLUT. [MSYS2 setup](https://www.msys2.org/), [FreeGLUT package](https://packages.msys2.org/packages/mingw-w64-x86_64-freeglut)

```bash
pacman -S --needed mingw-w64-x86_64-gcc mingw-w64-x86_64-freeglut
```

From the repository root, build and run a program. Each lab or assignment source builds into its own executable.

```bash
mkdir -p build
g++ -std=c++17 labs/lab-01/interactive-house.cpp -o build/lab-01.exe -lfreeglut -lopengl32 -lglu32
./build/lab-01.exe
```

## Textbook

Donald Hearn and M. Pauline Baker, *Computer Graphics, C Version*, 2nd edition. [Pearson catalog](https://in.pearson.com/content/dam/region-growth/india/pearson-india/Support/pdf/06-CSE.pdf)
