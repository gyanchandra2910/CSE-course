#include "shape_class.h"
using namespace std;

void Point::printShapeDetails() const
{
    cout << "Point(" << x << ", " << y << ")" << endl;
}

void Point::printShapeName() const
{
    cout << "Shape: Point" << endl;
}

void Circle::printShapeDetails() const
{
    cout << "Circle(center=(" << x << ", " << y << "), radius=" << radius << ")" << endl;
    cout << "Area: " << area() << endl;
}

void Circle::printShapeName() const
{
    cout << "Shape: Circle" << endl;
}

float Circle::area() const
{
    return PI * radius * radius;
}

void Cylinder::printShapeDetails() const
{
    cout << "Cylinder(base center=(" << x << ", " << y << "), radius=" << radius << ", height=" << height << ")" << endl;
    cout << "Surface Area: " << area() << endl;
    cout << "Volume: " << volume() << endl;
}

void Cylinder::printShapeName() const
{
    cout << "Shape: Cylinder" << endl;
}

float Cylinder::area() const
{
    return 2 * PI * radius * (radius + height);
}

float Cylinder::volume() const
{
    return PI * radius * radius * height;
}
