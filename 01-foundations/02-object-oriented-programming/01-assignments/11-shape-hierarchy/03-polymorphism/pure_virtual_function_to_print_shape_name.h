#include <iostream>

class Shape
{
public:
    virtual void printShapeName() = 0;    // Pure virtual function to print shape name
    virtual void printShapeDetails() = 0; // Pure virtual function to print shape details
    virtual double area() = 0;            // Abstract function to calculate area
    virtual double volume() = 0;          // Abstract function to calculate volume
    virtual ~Shape() {}                   // Virtual destructor
};

// 2D Shape class inherits virtually from Shape
class TwoDShape : virtual public Shape
{
public:
    virtual double area() = 0; // All 2D shapes must have an area
};

// 3D Shape class inherits virtually from Shape
class ThreeDShape : virtual public Shape
{
public:
    virtual double volume() = 0; // All 3D shapes must have a volume
};

// New derived class using multiple inheritance from both TwoDShape and ThreeDShape
class ComplexShape : public TwoDShape, public ThreeDShape
{
protected:
    double radius, height;

public:
    ComplexShape(double r, double h); // Constructor to initialize radius and height

    void printShapeName() override;    // Print the shape name
    void printShapeDetails() override; // Print details of the shape

    double area() override;   // Calculate area (of the 2D base)
    double volume() override; // Calculate volume
};

