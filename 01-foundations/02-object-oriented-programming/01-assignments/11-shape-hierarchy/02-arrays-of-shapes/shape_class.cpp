#include "shape_class.h"
using namespace std;

// Circle (2D)
void Circle::printShapeDetails() const
{
    cout << "Circle(radius=" << radius << ")" << endl;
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

// Rectangle (2D)
void Rectangle::printShapeDetails() const
{
    cout << "Rectangle(length=" << length << ", width=" << width << ")" << endl;
    cout << "Area: " << area() << endl;
}

void Rectangle::printShapeName() const
{
    cout << "Shape: Rectangle" << endl;
}

float Rectangle::area() const
{
    return length * width;
}

// Triangle (2D)
void Triangle::printShapeDetails() const
{
    cout << "Triangle(base=" << base << ", height=" << height << ")" << endl;
    cout << "Area: " << area() << endl;
}

void Triangle::printShapeName() const
{
    cout << "Shape: Triangle" << endl;
}

float Triangle::area() const
{
    return 0.5 * base * height;
}

// Cylinder (3D)
void Cylinder::printShapeDetails() const
{
    cout << "Cylinder(radius=" << radius << ", height=" << height << ")" << endl;
    cout << "Surface Area: " << area() << endl;
    cout << "Volume: " << volume() << endl;
    cout << "Lateral Surface Area: " << lateralSurfaceArea() << endl;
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

float Cylinder::lateralSurfaceArea() const
{
    return 2 * PI * radius * height;
}

// Sphere (3D)
void Sphere::printShapeDetails() const
{
    cout << "Sphere(radius=" << radius << ")" << endl;
    cout << "Surface Area: " << area() << endl;
    cout << "Volume: " << volume() << endl;
}

void Sphere::printShapeName() const
{
    cout << "Shape: Sphere" << endl;
}

float Sphere::area() const
{
    return 4 * PI * radius * radius;
}

float Sphere::volume() const
{
    return (4.0 / 3) * PI * radius * radius * radius;
}

// Cone (3D)
void Cone::printShapeDetails() const
{
    cout << "Cone(radius=" << radius << ", height=" << height << ")" << endl;
    cout << "Surface Area: " << area() << endl;
    cout << "Volume: " << volume() << endl;
    cout << "Lateral Surface Area: " << lateralSurfaceArea() << endl;
}

void Cone::printShapeName() const
{
    cout << "Shape: Cone" << endl;
}

float Cone::area() const
{
    return PI * radius * (radius + sqrt(radius * radius + height * height));
}

float Cone::volume() const
{
    return (1.0 / 3) * PI * radius * radius * height;
}

float Cone::lateralSurfaceArea() const
{
    return PI * radius * sqrt(radius * radius + height * height);
}
