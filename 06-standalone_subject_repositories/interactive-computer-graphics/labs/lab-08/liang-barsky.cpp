#include <GL/glut.h>
#include <algorithm>
#include <iostream>

using namespace std;

// Define a rectangular clipping window
int xl = 150, xd = 100, xr = 450, xu = 300;

// Define the line endpoints 
int px1 = 50, py1 = 50, px2 = 550, py2 = 350;

double cx1, cy1, cx2, cy2;
bool visible = false;

void liangBarsky(int x1, int y1, int x2, int y2) {
    double dx = x2 - x1, dy = y2 - y1;
    double p[4] = {-dx, dx, -dy, dy};
    double q[4] = {double(x1 - xl), double(xr - x1),
                   double(y1 - xd), double(xu - y1)};
    double t1 = 0, t2 = 1;

    for (int i = 0; i < 4; i++) {
        if (p[i] == 0) {
            if (q[i] < 0) return;
            continue;
        }

        double r = q[i] / p[i];
        if (p[i] < 0) t1 = max(t1, r);
        else t2 = min(t2, r);
    }

    if (t1 > t2) return;

    visible = true;
    cx1 = x1 + t1 * dx;
    cy1 = y1 + t1 * dy;
    cx2 = x1 + t2 * dx;
    cy2 = y1 + t2 * dy;
}

void display() {
    glClear(GL_COLOR_BUFFER_BIT);

    // Display the clipping window 
    glColor3f(1.0, 1.0, 1.0); 
    glLineWidth(2);
    glBegin(GL_LINE_LOOP);
        glVertex2i(xl, xd);
        glVertex2i(xr, xd);
        glVertex2i(xr, xu);
        glVertex2i(xl, xu);
    glEnd();

    //Display the original line 
    glColor3f(1.0, 0.5, 0.0); 
    glLineWidth(2);
    glBegin(GL_LINES);
        glVertex2i(px1, py1);
        glVertex2i(px2, py2);
    glEnd();

    //Display the clipped line segment Green
    if (visible) {
        glColor3f(0.0, 1.0, 0.0); 
        glLineWidth(5);
        if (cx1 == cx2 && cy1 == cy2) {
            glPointSize(7);
            glBegin(GL_POINTS);
                glVertex2d(cx1, cy1);
            glEnd();
        } else {
            glBegin(GL_LINES);
                glVertex2d(cx1, cy1);
                glVertex2d(cx2, cy2);
            glEnd();
        }
    }
    glFlush();
}

void init() {
    glClearColor(0.0, 0.0, 0.0, 1.0); // Black background
    glMatrixMode(GL_PROJECTION);
    glLoadIdentity();
    gluOrtho2D(0.0, 600.0, 0.0, 400.0); // Scaled to clearly show (50,50) to (550, 350)
}

int main(int argc, char **argv) {
    liangBarsky(px1, py1, px2, py2);

    glutInit(&argc, argv);
    glutInitDisplayMode(GLUT_SINGLE | GLUT_RGB);
    glutInitWindowSize(800, 600);
    glutCreateWindow("Liang-Barsky Line Clipping");
    
    init();
    glutDisplayFunc(display);
    glutMainLoop();
    return 0;
}