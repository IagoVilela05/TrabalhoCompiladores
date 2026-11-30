{
  int w;
  int d;
  w = 0;
  while (w < 4) {
    w += 1;
    if (w == 2) continue;
    print(w);
  }

  d = 0;
  do {
    d += 1;
    if (d == 2) continue;
    print(d * 10);
  } while (d < 3);
}
