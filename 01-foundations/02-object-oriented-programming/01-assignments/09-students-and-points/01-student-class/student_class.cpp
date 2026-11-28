#include "student_class.h"

int Student::studentCount = 0;
int Graduate::graduateCount = 0;

Student :: Student(string fn, string ln, bool isGraduate) : fname(fn), lname(ln), id(0) {
    if (isGraduate) {
        cout << "Student constructor called for a graduate student" << endl;
    } else {
        id = ++studentCount;
        cout << "Constructor called for student#" << id << endl;
    }
}

ostream& operator<<(ostream &o, Student &s) {
    o << "Name: " << s.fname << " " << s.lname << endl;
    return o;
}

Student :: ~Student() {
    if (id != 0) {
        cout << "Destructor called for student#" << id << endl;
    } else {
        cout << "Student destructor called for a graduate student" << endl;
    }
}

Graduate :: Graduate(string fn, string ln, string deg) : Student(fn, ln, true), degree(deg) {
    id = ++graduateCount;
    cout << "Constructor called for graduate#" << id << endl;
}

ostream& operator<<(ostream &o, Graduate &g) {
    o << "Name: " << g.fname << " " << g.lname << endl;
    o << "Degree: " << g.degree << endl;
    return o;
}

Graduate :: ~Graduate() {
    cout << "Destructor called for graduate#" << id << endl;
}
