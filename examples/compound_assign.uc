{
  int x;
  int[3] a;
  int[2][2] m;
  record {
    int v;
  } r;
  int # p;

  x = 10;
  x += 5;
  x -= 3;
  x *= 2;
  x /= 4;
  print(x);

  a[1] = 20;
  a[1] += 7;
  a[1] -= 2;
  print(a[1]);

  m[1][1] = 3;
  m[1][1] *= 4;
  print(m[1][1]);

  r.v = 100;
  r.v /= 5;
  print(r.v);

  p = &x;
  #p += 4;
  print(x);
}
