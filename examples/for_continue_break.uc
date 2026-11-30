{
  int soma;
  soma = 0;
  for (int i = 0; i < 10; i += 1) {
    int tmp;
    tmp = i * 2;
    if (i == 1 || i == 3) {
      continue;
    }
    if (i == 5) {
      break;
    }
    soma += tmp;
  }
  print(soma);
}
