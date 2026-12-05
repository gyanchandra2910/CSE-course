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

void display() {
    glClear(GL_COLOR_BUFFER_BIT);
    glColor3f(0.0f, 0.0f, 0.0f);

    // Six sides of the benzene ring.
    drawLine(480, 340, 550, 300);
    drawLine(550, 300, 550, 220);
    drawLine(550, 220, 480, 180);
    drawLine(480, 180, 410, 220);
    drawLine(410, 220, 410, 300);
    drawLine(410, 300, 480, 340);

    // Three alternating double bonds.
    drawLine(481, 326, 537, 294);
    drawLine(537, 226, 481, 194);
    drawLine(422, 292, 422, 228);

    // Four hydrogen atoms attached to the ring.
    drawLine(410, 300, 366, 322);
    drawLine(550, 300, 594, 322);
    drawLine(410, 220, 366, 198);
    drawLine(550, 220, 594, 198);
    text(350, 320, "H");
    text(610, 320, "H");
    text(350, 188, "H");
    text(610, 188, "H");

    // Para hydroxyl group.
    drawLine(480, 180, 480, 146);
    text(480, 123, "OH");

    // Acetamide group: ring-NH-C(=O)-CH3.
    drawLine(480, 340, 480, 390);
    text(480, 400, "NH");
    drawLine(410, 440, 461, 413); 
    drawLine(361, 417, 410, 440);
    drawLine(406, 440, 406, 482);
    drawLine(414, 440, 414, 482);
    text(410, 495, "O");

    // H3C with a subscript 3.
    glRasterPos2i(316, 408);
    glutBitmapCharacter(GLUT_BITMAP_HELVETICA_18, 'H');
    glRasterPos2i(330, 403);
    glutBitmapCharacter(GLUT_BITMAP_HELVETICA_12, '3');
    glRasterPos2i(338, 408);
    glutBitmapCharacter(GLUT_BITMAP_HELVETICA_18, 'C');
    glFlush();
}

int main(int argc, char** argv) {
    glutInit(&argc, argv);
    glutInitDisplayMode(GLUT_SINGLE | GLUT_RGB);
    glutInitWindowSize(900, 600);
    glutCreateWindow("Q3 - Paracetamol");
    glClearColor(1.0f, 1.0f, 1.0f, 1.0f);
    glPointSize(1.0f);
    glMatrixMode(GL_PROJECTION);
    glLoadIdentity();
    gluOrtho2D(0, 900, 0, 600);
    glMatrixMode(GL_MODELVIEW);
    glLoadIdentity();
    glutDisplayFunc(display);
    glutMainLoop();
    return 0;
}
