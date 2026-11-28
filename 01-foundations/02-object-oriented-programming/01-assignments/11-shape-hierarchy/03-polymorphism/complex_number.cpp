// main.cpp
#include "pure_virtual_function_to_print_shape_name.h"
#include <iostream>

using namespace std;

int main()
{
    // Create a ComplexShape object (inherits from TwoDShape and ThreeDShape)
    ComplexShape cs(5, 10); // radius = 5, height = 10

    // Using polymorphism to call methods
    Shape *shape = &cs; // Pointing to the ComplexShape object using Shape pointer

    shape->printShapeName();                       // Calls ComplexShape's printShapeName
    shape->printShapeDetails();                    // Calls ComplexShape's printShapeDetails
    cout << "Area: " << shape->area() << endl;     // Calls ComplexShape's area
    cout << "Volume: " << shape->volume() << endl; // Calls ComplexShape's volume

    return 0;
}
