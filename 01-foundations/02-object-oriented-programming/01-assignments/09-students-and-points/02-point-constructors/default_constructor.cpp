#include "point_class.h"


Point::Point() : x(0), y(0) {} // Default constructor

Point::Point(int a, int b) : x(a), y(b) {} // Parameterized constructor

ostream &operator<<(ostream &os, const Point &point)
{
    os << "Point(" << point.x << ", " << point.y << ")";
    return os;
}

istream &operator>>(istream &is, Point &point)
{
    cout << "Enter x coordinate: ";
    is >> point.x;
    cout << "Enter y coordinate: ";
    is >> point.y;
    return is;
}

// Implementation of Circle methods
Circle::Circle() : Point(), radius(0) {} // Default constructor

Circle::Circle(int a, int b, int r) : Point(a, b), radius(r) {} // Parameterized constructor

float Circle::area() const
{
    return PI * radius * radius; // Calculate area
}

ostream &operator<<(ostream &os, const Circle &circle)
{
    os << "Circle(center=" << static_cast<Point>(circle) << ", radius=" << circle.radius << ")";
    os << ", Area=" << circle.area(); // Include area in output
    return os;
}

istream &operator>>(istream &is, Circle &circle)
{
    is >> static_cast<Point &>(circle); // Read base Point
    cout << "Enter radius: ";
    is >> circle.radius;
    return is;
}

// Implementation of Cylinder methods
Cylinder::Cylinder() : Circle(), height(0) {} // Default constructor

Cylinder::Cylinder(int r, int h) : Circle(0, 0, r), height(h) {} // Parameterized constructor

float Cylinder::volume() const
{
    return area() * height; // Calculate volume
}

ostream &operator<<(ostream &os, const Cylinder &cylinder)
{
    os << "Cylinder(base=" << static_cast<Circle>(cylinder) << ", height=" << cylinder.height << ")";
    os << ", Volume=" << cylinder.volume(); // Include volume in output
    return os;
}

istream &operator>>(istream &is, Cylinder &cylinder)
{
    is >> static_cast<Circle &>(cylinder); // Read base Circle
    cout << "Enter height: ";
    is >> cylinder.height;
    return is;
}
