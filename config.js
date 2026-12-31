// AJUSTES DO CANDLE LAB
// Mude só os números, salve o arquivo e atualize a página (F5).
window.CONFIG = {
  capital: 1000,          // quanto você tem (na moeda da conta)
  riscoPorTrade: 0.5,      // % do capital que aceita perder em UMA operação
  periodoATR: 14,         // candles usados para medir a volatilidade
  stopEmATR: 2,           // distância do stop = 2 x volatilidade
  alvoEmR: 2,             // alvo = 2 x o que está em risco
  custoPorTrade: 0.00012  // spread + taxas, em preço (0.00012 = 1,2 pip no EUR/USD)
};
