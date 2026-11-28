#include "circle_class.h"
using namespace std;
Circle::Circle(Point c, double r)
{
    centre = c;
    radius = r;
}

Circle::Circle() : centre(Point()), radius(0) {}

double Circle::calculateArea()
{
    return 3.14 * radius * radius;
}

void Circle::displayArea()
{
    cout<<endl;
    cout << "The area of circle with centre where "<<endl;
    centre.displayPoint();
    cout << "of radius" << radius << "is" << calculateArea()<<endl;
}
