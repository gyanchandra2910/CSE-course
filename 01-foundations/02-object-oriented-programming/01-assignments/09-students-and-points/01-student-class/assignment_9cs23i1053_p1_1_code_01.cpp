#include "student_class.h"

int main() {
    Student s1("John", "Doe");
    Graduate g1("Jane", "Smith", "MSc");

    static Student s2("Emily", "Clark");
    static Graduate g2("Frank", "Green", "MA");

    {
        Student s3("Charlie", "Davis");
        Graduate g3("Diana", "Evans", "MBA");
    }

    return 0;
}