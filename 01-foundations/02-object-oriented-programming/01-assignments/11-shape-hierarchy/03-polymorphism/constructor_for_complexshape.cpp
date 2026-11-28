// ShapeFunctions.cpp
#include "pure_virtual_function_to_print_shape_name.h"
#include <iostream>
#include <cmath>

using namespace std;

// Constructor for ComplexShape (inherits from both TwoDShape and ThreeDShape)
ComplexShape::ComplexShape(double r, double h) : radius(r), height(h) {}

void ComplexShape::printShapeName()
{
    cout << "ComplexShape" << endl;
}

void ComplexShape::printShapeDetails()
{
    cout << "Radius: " << radius << ", Height: " << height << endl;
}

double ComplexShape::area()
{
    return M_PI * radius * radius; // Area of the circle base (2D)
}

double ComplexShape::volume()
{
    return area() * height; // Volume of the shape (like a cylinder)
}
