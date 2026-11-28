#include <iostream>

using namespace std;

// Global variable
int globalValue = 100;

class Sample
{
public:
    int instanceValue;
    static int staticValue;

    Sample() { cout << "Created\n"; }
    ~Sample() { cout << "Destroyed\n"; }

    void show() const
    {
        cout << "Instance: " << instanceValue << " | Static: " << staticValue << endl;
    }

    static void showStatic()
    {
        cout << "Static: " << staticValue << endl;
    }
};

// Initialize static member
int Sample::staticValue = 200;

void demoLocal()
{
    Sample localObj;
    localObj.instanceValue = 10;
    cout << "\nLocal scope:\n";
    localObj.show();
}

void demoStatic()
{
    static Sample staticObj;
    staticObj.instanceValue = 20;
    cout << "\nStatic scope:\n";
    staticObj.show();
}

void demoDynamic()
{
    Sample *dynObj = new Sample();
    dynObj->instanceValue = 30;
    cout << "\nDynamic scope:\n";
    dynObj->show();
    delete dynObj;
}

int main()
{
    cout << "Global value: " << globalValue << endl;

    demoLocal();
    demoStatic();
    demoStatic(); // Shows persistence
    demoDynamic();

    cout << "\nStatic member in main():\n";
    Sample::showStatic();

    return 0;
}
