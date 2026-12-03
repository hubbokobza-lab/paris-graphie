// Recherche d'adresse -> bonne carte (Grand Paris).
// Le géocodeur IGN (https://data.geopf.fr/geocodage/search?q=...&limit=8&autocomplete=1) renvoie pour chaque
// résultat properties.citycode (arrondissement pour Paris : 75101..75120), postcode et depcode.
// Usage :
//   const R = await chargerRoutage('index/routage.json');
//   const res = filtrerMGP(R, geojson.features);        // ne garder que les adresses de la Métropole
//   const carte = carteDeResultat(R, res[0]);           // '75' | '92' | '93' | '94' | null
//   if (carte !== carteCourante) ouvrirCarte(carte, res[0].geometry.coordinates);   // puis zoom sur l'adresse

export async function chargerRoutage(url) {
  return (await fetch(url)).json();
}

export function carteDeResultat(R, feature) {
  const p = feature.properties || {};
  return R.par_insee[p.citycode]
      || R.par_code_postal[p.postcode]
      || null;                       // hors Métropole : ne pas changer de carte
}

export function filtrerMGP(R, features) {
  return features.filter(f => carteDeResultat(R, f) !== null);
}
