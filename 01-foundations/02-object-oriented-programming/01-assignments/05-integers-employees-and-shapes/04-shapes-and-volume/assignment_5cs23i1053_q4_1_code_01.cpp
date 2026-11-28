#include "point_class.h"
Point::Point(double x, double y)
{
    xcord = x;
    ycord = y;
}

void Point::displayPoint()
{
    cout << "The x coordinate is" << xcord << endl;
    cout << "and the y coordinate is" << ycord << endl;
}