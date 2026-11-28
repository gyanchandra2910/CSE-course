#include "shape_class.h"
using namespace std;

int main()
{
    Shape *shapes[3];

    shapes[0] = new Point(1, 2);
    shapes[1] = new Circle(3, 4, 5);
    shapes[2] = new Cylinder(6, 7, 8, 9);

    for (int i = 0; i < 3; i++)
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
