#include "volume_class.h"

using namespace std;

int main()
{
    int a, b, c, d;
    cout << "Enter the x and y coordinate" << endl;
    cin >> a >> b;

    cout << "Enter the radius of circle " << endl;
    cin >> c;

    cout << "Enter the height of cylinder with given circle" << endl;
    cin >> d;
    
    Point center(a, b);

    Circle circle(center, c);

    Volume cylinder(circle, d);

    circle.displayArea();

    cylinder.displayVolume();

    return 0;
}
