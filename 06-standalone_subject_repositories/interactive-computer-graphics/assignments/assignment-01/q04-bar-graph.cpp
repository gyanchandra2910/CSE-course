#include <GL/glut.h>
#include <cstdlib>
#include <cstdio>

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

// Draw a centered label. Geometry is drawn by drawLine().
void text(int x, int y, const char* s) {
    int width = 0;
    for (int i = 0; s[i]; i++)
        width += glutBitmapWidth(GLUT_BITMAP_HELVETICA_18, s[i]);
    glRasterPos2i(x - width/2, y);
    for (int i = 0; s[i]; i++)
        glutBitmapCharacter(GLUT_BITMAP_HELVETICA_18, s[i]);
}

// Data read from the assignment's reference graph.
int values[] = {75, 55, 80, 90};
const char* days[] = {"Monday", "Tuesday", "Wednesday", "Thursday"};

void rectangle(int x1, int y1, int x2, int y2) {
    drawLine(x1, y1, x2, y1);
    drawLine(x2, y1, x2, y2);
    drawLine(x2, y2, x1, y2);
    drawLine(x1, y2, x1, y1);
}

void display() {
    glClear(GL_COLOR_BUFFER_BIT);

    // Horizontal grid lines, five people apart.
    glColor3f(0.65f, 0.70f, 0.72f);
    for (int v = 5; v <= 100; v += 5)
        drawLine(180, 100 + 4*v, 850, 100 + 4*v);

    glColor3f(0.0f, 0.0f, 0.0f);
    drawLine(180, 100, 850, 100);  // X axis
    drawLine(180, 100, 180, 500);  // Y axis

    char number[10];
    for (int v = 0; v <= 100; v += 20) {
        std::sprintf(number, "%d", v);
        text(155, 94 + 4*v, number);
    }
    text(80, 310, "Number of");
    text(80, 285, "people");

    for (int i = 0; i < 4; i++) {
        int x = 270 + 160*i;
        int top = 100 + 4*values[i];

        // Fill each bar with horizontal Bresenham lines.
        glColor3f(0.62f, 0.65f, 0.67f);
        for (int y = 101; y < top; y++)
            drawLine(x - 27, y, x + 27, y);

        glColor3f(0.0f, 0.0f, 0.0f);
        rectangle(x - 28, 100, x + 28, top);
        text(x, 70, days[i]);
        std::sprintf(number, "%d", values[i]);
        text(x, top + 12, number);
    }
    glFlush();
}

int main(int argc, char** argv) {
    glutInit(&argc, argv);
    glutInitDisplayMode(GLUT_SINGLE | GLUT_RGB);
    glutInitWindowSize(900, 620);
    glutCreateWindow("Q4 - Bar Graph");
    glClearColor(0.89f, 0.95f, 0.97f, 1.0f);
    glPointSize(1.0f);
    glMatrixMode(GL_PROJECTION);
    glLoadIdentity();
    gluOrtho2D(0, 900, 0, 620);
    glMatrixMode(GL_MODELVIEW);
    glLoadIdentity();
    glutDisplayFunc(display);
    glutMainLoop();
    return 0;
}
