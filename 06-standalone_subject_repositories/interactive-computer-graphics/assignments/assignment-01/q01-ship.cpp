#include <GL/glut.h>
#include <cstdlib>

// Bresenham line drawing algorithm: works in all directions.
void drawLine(int x1, int y1, int x2, int y2) {
    int dx = abs(x2 - x1), dy = abs(y2 - y1);
    int sx = (x1 < x2) ? 1 : -1;
    int sy = (y1 < y2) ? 1 : -1;
    int err = dx - dy;

    glBegin(GL_POINTS);
    while (true) {
        glVertex2i(x1, y1);
        if (x1 == x2 && y1 == y2) break;
        int e2 = 2 * err;
        if (e2 > -dy) { err -= dy; x1 += sx; }
        if (e2 < dx)  { err += dx; y1 += sy; }
    }
    glEnd();
}

// Midpoint Circle algorithm with eight-way symmetry.
void drawCircle(int xc, int yc, int r) {
    int x = 0, y = r;
    int p = 1 - r;

    glBegin(GL_POINTS);
    while (x <= y) {
        glVertex2i(xc + x, yc + y);
        glVertex2i(xc - x, yc + y);
        glVertex2i(xc + x, yc - y);
        glVertex2i(xc - x, yc - y);
        glVertex2i(xc + y, yc + x);
        glVertex2i(xc - y, yc + x);
        glVertex2i(xc + y, yc - x);
        glVertex2i(xc - y, yc - x);
        x++;
        if (p < 0) p += 2*x + 1;
        else { y--; p += 2*(x - y) + 1; }
    }
    glEnd();
}

void display() {
    glClear(GL_COLOR_BUFFER_BIT);
    glColor3f(0.0f, 0.0f, 0.0f);

    // Ship hull and two stripes.
    drawLine(80, 320, 850, 280);
    drawLine(850, 280, 820, 100);
    drawLine(820, 100, 190, 100);
    drawLine(190, 100, 80, 320);
    drawLine(165, 150, 828, 150);
    drawLine(178, 125, 824, 125);

    // Cabin and the small front deck.
    drawLine(240, 312, 240, 395);
    drawLine(240, 395, 810, 350);
    drawLine(810, 350, 810, 282);
    drawLine(85, 320, 85, 350);
    drawLine(85, 350, 270, 338);
    drawLine(270, 338, 270, 310);

    // Two chimneys.
    drawLine(705, 359, 705, 425);
    drawLine(705, 425, 732, 425);
    drawLine(732, 425, 732, 356);
    drawLine(758, 354, 758, 465);
    drawLine(758, 465, 785, 465);
    drawLine(785, 465, 785, 352);

    // Two double-ring portholes and three cabin windows.
    drawCircle(245, 235, 32);
    drawCircle(245, 235, 26);
    drawCircle(340, 230, 32);
    drawCircle(340, 230, 26);
    drawCircle(575, 333, 18);
    drawCircle(630, 330, 18);
    drawCircle(685, 327, 18);
    glFlush();
}

int main(int argc, char** argv) {
    glutInit(&argc, argv);
    glutInitDisplayMode(GLUT_SINGLE | GLUT_RGB);
    glutInitWindowSize(930, 550);
    glutCreateWindow("Q1 - Ship");
    glClearColor(1.0f, 1.0f, 1.0f, 1.0f);
    glPointSize(1.0f);
    glMatrixMode(GL_PROJECTION);
    glLoadIdentity();
    gluOrtho2D(0, 930, 0, 550);
    glMatrixMode(GL_MODELVIEW);
    glLoadIdentity();
    glutDisplayFunc(display);
    glutMainLoop();
    return 0;
}
