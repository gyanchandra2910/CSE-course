#include "shape_class.h"
using namespace std;

int main()
{
    Shape *shapes[6]; // declares an array of 6 pointers

    // 2D Shapes
    shapes[0] = new Circle(5);
    shapes[1] = new Rectangle(4, 6);
    shapes[2] = new Triangle(3, 7);

    // 3D Shapes
    shapes[3] = new Cylinder(3, 7);
    shapes[4] = new Sphere(5);
    shapes[5] = new Cone(4, 6);

    for (int i = 0; i < 6; i++)
    {
        shapes[i]->printShapeName();
        shapes[i]->printShapeDetails();
        cout << "Area: " << shapes[i]->area() << endl;
        cout << "Volume: " << shapes[i]->volume() << endl;
        cout << endl;
        delete shapes[i];
    }

    return 0;
}
