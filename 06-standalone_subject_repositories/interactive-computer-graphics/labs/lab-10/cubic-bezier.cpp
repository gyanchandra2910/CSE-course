#include <GL/glut.h>

struct Point {
    float x, y;
};

Point P = {100, 100};
Point Q = {150, 300};
Point R = {350, 300};
Point S = {400, 100};

Point bezier(float t) {
    float u = 1.0f - t;
    Point b;
    b.x = u*u*u*P.x + 3*u*u*t*Q.x + 3*u*t*t*R.x + t*t*t*S.x;
    b.y = u*u*u*P.y + 3*u*u*t*Q.y + 3*u*t*t*R.y + t*t*t*S.y;
    return b;
}

void display() {
    glClear(GL_COLOR_BUFFER_BIT);

    // Gray: control polygon P-Q-R-S
    glColor3f(0.6f, 0.6f, 0.6f);
    glLineWidth(2.0f);
    glBegin(GL_LINE_STRIP);
        glVertex2f(P.x, P.y);
        glVertex2f(Q.x, Q.y);
        glVertex2f(R.x, R.y);
        glVertex2f(S.x, S.y);
    glEnd();

    // Blue: cubic Bezier curve, t = 0 to 1
    glColor3f(0.0f, 0.2f, 1.0f);
    glLineWidth(3.0f);
    glBegin(GL_LINE_STRIP);
    for (int i = 0; i <= 1000; i++) {
        float t = i / 1000.0f;
        Point b = bezier(t);
        glVertex2f(b.x, b.y);
    }
    glEnd();

    // Red: four control points
    glColor3f(1.0f, 0.0f, 0.0f);
    glPointSize(8.0f);
    glBegin(GL_POINTS);
        glVertex2f(P.x, P.y);
        glVertex2f(Q.x, Q.y);
        glVertex2f(R.x, R.y);
        glVertex2f(S.x, S.y);
    glEnd();

    glFlush();
}

void init() {
    glClearColor(1.0f, 1.0f, 1.0f, 1.0f);
    glMatrixMode(GL_PROJECTION);
    glLoadIdentity();
    gluOrtho2D(0, 500, 0, 400);
}

int main(int argc, char** argv) {
    glutInit(&argc, argv);
    glutInitDisplayMode(GLUT_SINGLE | GLUT_RGB);
    glutInitWindowSize(500, 400);
    glutCreateWindow("Cubic Bezier Curve");
    init();
    glutDisplayFunc(display);
    glutMainLoop();
    return 0;
}
