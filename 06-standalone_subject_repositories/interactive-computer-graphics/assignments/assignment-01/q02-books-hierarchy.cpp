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

// Draw a centered label. Geometry is drawn by drawLine().
void text(int x, int y, const char* s) {
    int width = 0;
    for (int i = 0; s[i]; i++)
        width += glutBitmapWidth(GLUT_BITMAP_HELVETICA_18, s[i]);
    glRasterPos2i(x - width/2, y);
    for (int i = 0; s[i]; i++)
        glutBitmapCharacter(GLUT_BITMAP_HELVETICA_18, s[i]);
}

void box(int x, int y, const char* label) {
    drawLine(x - 95, y - 23, x + 95, y - 23);
    drawLine(x + 95, y - 23, x + 95, y + 23);
    drawLine(x + 95, y + 23, x - 95, y + 23);
    drawLine(x - 95, y + 23, x - 95, y - 23);
    text(x, y - 6, label);
}

void display() {
    glClear(GL_COLOR_BUFFER_BIT);
    glColor3f(0.0f, 0.0f, 0.0f);

    // Connections end at the box boundaries.
    drawLine(480, 512, 480, 458);
    drawLine(480, 412, 230, 313);
    drawLine(480, 412, 730, 313);
    drawLine(730, 267, 580, 163);
    drawLine(730, 267, 880, 163);

    box(480, 535, "Books");
    box(480, 435, "Programming");
    box(230, 290, "Databases");
    box(730, 290, "Languages");
    box(580, 140, "Java");
    box(880, 140, "Python");
    glFlush();
}

int main(int argc, char** argv) {
    glutInit(&argc, argv);
    glutInitDisplayMode(GLUT_SINGLE | GLUT_RGB);
    glutInitWindowSize(1050, 650);
    glutCreateWindow("Q2 - Books Hierarchy");
    glClearColor(1.0f, 1.0f, 1.0f, 1.0f);
    glPointSize(1.0f);
    glMatrixMode(GL_PROJECTION);
    glLoadIdentity();
    gluOrtho2D(0, 1050, 0, 650);
    glMatrixMode(GL_MODELVIEW);
    glLoadIdentity();
    glutDisplayFunc(display);
    glutMainLoop();
    return 0;
}
