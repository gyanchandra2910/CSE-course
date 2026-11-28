#include <iostream>
using namespace std;
class Simple
{
private:
    int id;
public:
    void getid(int a);
    void displayId() ;
};

void Simple::getid(int a)
{
    id = a;
}

void Simple::displayId() 
{
   cout << "The ID is: " << id << std::endl;
}

int main()
{
    int a;
    cout << "Enter ID: ";
    cin >> a;

    Simple obj;
    obj.getid(a);
    obj.displayId();

    return 0;
}
