"""Esperimento 45b: la fase cieca dopo l'inversione e il costo del decadimento (vedi README).

Stesso compito e codice della prova 45 (rigidita.py), con altre condizioni:
- la media del premio R̄ più rapida (τ_R 5 invece di 20), sola e con il decadimento λ;
- il decadimento λ da solo con la decisione 100 cicli dopo lo stimolo, senza inversioni.

Uso: python rigidita_b.py CARTELLA_OUT [processi]   |   python rigidita_b.py CARTELLA_OUT --tabella
"""
import rigidita as R

R.CONDS.clear()
R.CONDS.update({
    "R̄ rapida (τ 5)": dict(tau_R=5.0),
    "R̄ rapida + λ 0,003": dict(tau_R=5.0, decay=0.003),
    "R̄ rapida + λ 0,01": dict(tau_R=5.0, decay=0.01),
    "decisione 100 cicli, λ 0,003": dict(rit=100, inverti=(), decay=0.003, semi=(0, 1, 2, 3)),
    "decisione 100 cicli, λ 0,01": dict(rit=100, inverti=(), decay=0.01, semi=(0, 1, 2, 3)),
})

if __name__ == "__main__":
    R.main()
