
#include "volume_class.h"

Volume::Volume(Circle base, double h)
{
    baseArea = base;
    height = h;
}

double Volume::calculateVolume()
{
    return baseArea.calculateArea() * height;
}

void Volume::displayVolume()
{
    cout << "The volume of the cylinder is " << calculateVolume() << endl;
}
