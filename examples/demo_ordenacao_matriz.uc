{
  // Programa nao trivial para demonstracao:
  // 1) Preenche vetor com for + escopo proprio + continue + atribuicao composta
  // 2) Ordena com Bubble Sort usando for aninhado e break antecipado
  // 3) Exibe os elementos ordenados e a soma acumulada
  int[6] v;
  int soma;
  bool trocou;

  v[0] = 42;
  v[1] = 15;
  v[2] = 8;
  v[3] = 23;
  v[4] = 4;
  v[5] = 16;

  // Ajuste de escala: pula indice 0 com continue e dobra indices impares
  for (int i = 0; i < 6; i += 1) {
    if (i == 0) continue;
    if (i == 1 || i == 3 || i == 5) {
      v[i] *= 2;
    } else {
      v[i] += 1;
    }
  }

  // Bubble Sort com parada antecipada (break)
  for (int i = 0; i < 5; i += 1) {
    trocou = false;
    for (int j = 0; j < 5 - i; j += 1) {
      if (v[j] > v[j + 1]) {
        int aux;
        aux = v[j];
        v[j] = v[j + 1];
        v[j + 1] = aux;
        trocou = true;
      }
    }
    if (!trocou) break;
  }

  soma = 0;
  for (int i = 0; i < 6; i += 1) {
    print(v[i]);
    soma += v[i];
  }
  print(soma);
}
