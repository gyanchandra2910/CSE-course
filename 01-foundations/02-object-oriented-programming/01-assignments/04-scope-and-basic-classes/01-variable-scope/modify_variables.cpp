#include <iostream>
using namespace std;

int globalVar = 10;

extern int externVar;
int externVar = 50;

void scopesAndStorage()
{
    int localVar = 20;
    static int staticLocalVar = 30;
    register int registerVar = 40;

    cout << "Inside scopesAndStorage function:" << endl;
    cout << "Global variable: " << globalVar << endl;
    cout << "Local variable: " << localVar << endl;
    cout << "Static local variable: " << staticLocalVar << endl;
    cout << "Register variable: " << registerVar << endl;
    cout << "Extern variable: " << externVar << endl
         << endl;

    // Modify variables
    localVar++;
    staticLocalVar++;
    registerVar++;
    externVar++;
    globalVar++;
}

int main()
{
    int externVar = 50; // Definition of externVar

    cout << "Global variable in main " << globalVar << endl;
    cout << "Extern variable in main " << externVar << endl
         << endl;

    scopesAndStorage();
    cout << "After modifying" << endl
         << endl;
    scopesAndStorage(); // Call the function again to show that the static variable keeps its updated value

    return 0;
}
