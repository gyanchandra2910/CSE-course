#include <GL/glut.h>
#include <cstdlib>
#include <cmath>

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

// Four levels: 1 + 2 + 4 + 8 = 15 nodes.
int nodeX[] = {500, 260, 740, 140, 380, 620, 860,
               80, 200, 320, 440, 560, 680, 800, 920};
int nodeY[] = {550, 420, 420, 290, 290, 290, 290,
               160, 160, 160, 160, 160, 160, 160, 160};
int radius = 30;

void connect(int parent, int child) {
    double dx = nodeX[child] - nodeX[parent];
    double dy = nodeY[child] - nodeY[parent];
    double length = std::sqrt(dx*dx + dy*dy);

    // Stop the line at each circle's boundary.
    int x1 = (int)std::round(nodeX[parent] + radius*dx/length);
    int y1 = (int)std::round(nodeY[parent] + radius*dy/length);
    int x2 = (int)std::round(nodeX[child] - radius*dx/length);
    int y2 = (int)std::round(nodeY[child] - radius*dy/length);
    drawLine(x1, y1, x2, y2);
}

void display() {
    glClear(GL_COLOR_BUFFER_BIT);
    glColor3f(0.0f, 0.0f, 0.0f);

    for (int i = 0; i < 7; i++) {
        connect(i, 2*i + 1);
        connect(i, 2*i + 2);
    }
    for (int i = 0; i < 15; i++)
        drawCircle(nodeX[i], nodeY[i], radius);
    glFlush();
}

int main(int argc, char** argv) {
    glutInit(&argc, argv);
    glutInitDisplayMode(GLUT_SINGLE | GLUT_RGB);
    glutInitWindowSize(1000, 650);
    glutCreateWindow("Q5 - Binary Tree");
    glClearColor(0.90f, 0.96f, 1.0f, 1.0f);
    glPointSize(1.0f);
    glMatrixMode(GL_PROJECTION);
    glLoadIdentity();
    gluOrtho2D(0, 1000, 0, 650);
    glMatrixMode(GL_MODELVIEW);
    glLoadIdentity();
    glutDisplayFunc(display);
    glutMainLoop();
    return 0;
}
