
#include <iostream>
using namespace std;

#define PI 3.14

class Point
{
protected:
    int x;
    int y;

public:
    Point();             // Default constructor
    Point(int a, int b); // Parameterized constructor
    ~Point() {}

    // Friend functions for input and output
    friend ostream &operator<<(ostream &os, const Point &point);
    friend istream &operator>>(istream &is, Point &point);
};

class Circle : public Point
{ // Inherit publicly
protected:
    int radius;

public:
    Circle();                    // Default constructor
    Circle(int a, int b, int r); // Parameterized constructor
    ~Circle() {}

    // Function to calculate area
    float area() const;

    // Friend functions for input and output
    friend ostream &operator<<(ostream &os, const Circle &circle);
    friend istream &operator>>(istream &is, Circle &circle);
};

class Cylinder : public Circle
{ // Inherit publicly
protected:
    int height;

public:
    Cylinder();             // Default constructor
    Cylinder(int r, int h); // Parameterized constructor
    ~Cylinder() {}

    // Function to calculate volume
    float volume() const;

    // Friend functions for input and output
    friend ostream &operator<<(ostream &os, const Cylinder &cylinder);
    friend istream &operator>>(istream &is, Cylinder &cylinder);
};
