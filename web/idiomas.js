// La clave es el texto en español. tests/pagina.test.mjs falla si a alguno le falta el inglés o el portugués.
export const TEXTOS = {
  'Si el agua vuelve hasta donde ya llegó, ¿qué queda debajo y quién se queda sin camino al hospital?': {
    en: 'If the water comes back to where it has already been, what ends up under it, and who loses the road to the hospital?',
    pt: 'Se a água voltar até onde já chegou, o que fica embaixo e quem perde o caminho para o hospital?' },
  'Hasta dónde llegó': { en: 'How far it reached', pt: 'Até onde chegou' },
  'Camino al hospital': { en: 'Road to the hospital', pt: 'Caminho ao hospital' },
  'Municipio': { en: 'Municipality', pt: 'Município' },
  'Todo el departamento': { en: 'The whole department', pt: 'Todo o departamento' },
  'Un día normal': { en: 'A normal day', pt: 'Um dia normal' },
  'Si vuelve el agua de 2011': { en: 'If the 2011 water returns', pt: 'Se a água de 2011 voltar' },
  'Todas': { en: 'All', pt: 'Todas' },
  'Código en GitHub': { en: 'Code on GitHub', pt: 'Código no GitHub' },
  'Toca cualquier punto del mapa': { en: 'Tap anywhere on the map', pt: 'Toque em qualquer ponto do mapa' },
  'Hectáreas inundadas por temporada. Elige una.': { en: 'Hectares flooded per season. Pick one.', pt: 'Hectares inundados por temporada. Escolha uma.' },
  'Sin contar Buenaventura, donde el satélite ve también la marea.': { en: 'Not counting Buenaventura, where the satellite also sees the tide.', pt: 'Sem contar Buenaventura, onde o satélite também vê a maré.' },
  'hectáreas quedaron bajo el agua': { en: 'hectares ended up under water', pt: 'hectares ficaram embaixo da água' },
  'hectáreas se inundaron al menos una vez': { en: 'hectares flooded at least once', pt: 'hectares inundaram ao menos uma vez' },
  'hectáreas se inundaron dos veces o más': { en: 'hectares flooded twice or more', pt: 'hectares inundaram duas vezes ou mais' },
  'personas viven hoy en esa tierra': { en: 'people live on that land today', pt: 'pessoas vivem hoje nessa terra' },
  'sedes educativas están ahí': { en: 'schools stand on it', pt: 'escolas ficam ali' },
  'km de vías la cruzan, sin contar puentes': { en: 'km of roads cross it, bridges aside', pt: 'km de vias a cruzam, sem contar pontes' },
  'Dónde vive más gente en esa tierra': { en: 'Where most people live on that land', pt: 'Onde vive mais gente nessa terra' },
  'Aquí no llegó el agua en ninguna de las seis temporadas.': { en: 'The water did not reach here in any of the six seasons.', pt: 'A água não chegou aqui em nenhuma das seis temporadas.' },
  'Aquí llegó el agua en {anios}.': { en: 'The water reached here in {anios}.', pt: 'A água chegou aqui em {anios}.' },
  'y': { en: 'and', pt: 'e' },
  'Veces que se inundó': { en: 'Times flooded', pt: 'Vezes que inundou' },
  'Se inundó en {anio}': { en: 'Flooded in {anio}', pt: 'Inundou em {anio}' },
  'Colegio en esa tierra': { en: 'School on that land', pt: 'Escola nessa terra' },
  'Hospital con urgencias': { en: 'Hospital with emergency room', pt: 'Hospital com pronto-socorro' },
  'Minutos hasta urgencias': { en: 'Minutes to an emergency room', pt: 'Minutos até o pronto-socorro' },
  'Minutos de más': { en: 'Extra minutes', pt: 'Minutos a mais' },
  'Más de {n}': { en: 'More than {n}', pt: 'Mais de {n}' },
  'Sin camino': { en: 'No way through', pt: 'Sem caminho' },
  'Vía cerrada': { en: 'Closed road', pt: 'Via fechada' },
  'Casi todo el mundo llega rápido: el promedio es de {n} minutos. Pero hay veredas a más de una hora.': {
    en: 'Almost everyone gets there fast: the average is {n} minutes. But some rural areas are more than an hour away.',
    pt: 'Quase todo mundo chega rápido: a média é de {n} minutos. Mas há zonas rurais a mais de uma hora.' },
  'En promedio son {n} minutos.': { en: 'The average is {n} minutes.', pt: 'A média é de {n} minutos.' },
  'Con el agua de 2011 en las vías de hoy, {n} personas tardarían al menos 5 minutos más o no tendrían por dónde pasar.': {
    en: 'With the 2011 water on today’s roads, {n} people would need at least 5 more minutes or would have no way through.',
    pt: 'Com a água de 2011 nas vias de hoje, {n} pessoas demorariam ao menos 5 minutos a mais ou não teriam por onde passar.' },
  'Con el agua de 2011, aquí nadie tardaría más en llegar.': { en: 'With the 2011 water, nobody here would take longer to get there.', pt: 'Com a água de 2011, ninguém aqui demoraria mais para chegar.' },
  'Según el margen de error del mapa, pueden ser entre {a} y {b}.': { en: 'Depending on the map’s margin of error, it could be between {a} and {b}.', pt: 'Conforme a margem de erro do mapa, podem ser entre {a} e {b}.' },
  'personas viven a más de una hora': { en: 'people live more than an hour away', pt: 'pessoas vivem a mais de uma hora' },
  'personas viven a más de 2 km de una vía del mapa': { en: 'people live more than 2 km from a mapped road', pt: 'pessoas vivem a mais de 2 km de uma via do mapa' },
  'personas tardarían 15 minutos más, o más': { en: 'people would need 15 more minutes, or longer', pt: 'pessoas demorariam 15 minutos a mais, ou mais' },
  'personas no tendrían camino en carro': { en: 'people would have no way through by car', pt: 'pessoas não teriam caminho de carro' },
  'Dónde se tarda más en promedio (minutos)': { en: 'Longest average trip (minutes)', pt: 'Onde se demora mais em média (minutos)' },
  'A quién le cambia más el viaje (personas)': { en: 'Whose trip changes most (people)', pt: 'Para quem a viagem muda mais (pessoas)' },
  'Un día normal: {n} min hasta {hospital}, {municipio}.': { en: 'Normal day: {n} min to {hospital}, {municipio}.', pt: 'Dia normal: {n} min até {hospital}, {municipio}.' },
  'Con el agua de 2011: {n} min hasta {hospital}, {municipio}.': { en: 'With the 2011 water: {n} min to {hospital}, {municipio}.', pt: 'Com a água de 2011: {n} min até {hospital}, {municipio}.' },
  'Con el agua de 2011 el viaje no cambia.': { en: 'With the 2011 water the trip does not change.', pt: 'Com a água de 2011 a viagem não muda.' },
  'Con el agua de 2011 no habría camino en carro.': { en: 'With the 2011 water there would be no way through by car.', pt: 'Com a água de 2011 não haveria caminho de carro.' },
  'Este punto queda a más de 2 km de una vía del mapa.': { en: 'This point is more than 2 km from a mapped road.', pt: 'Este ponto fica a mais de 2 km de uma via do mapa.' },
  'Este punto queda fuera del Valle del Cauca.': { en: 'This point is outside Valle del Cauca.', pt: 'Este ponto fica fora do Valle del Cauca.' },
  'Quitar el punto': { en: 'Clear the point', pt: 'Remover o ponto' },
  'Copiar enlace': { en: 'Copy link', pt: 'Copiar link' },
  'Copiado': { en: 'Copied', pt: 'Copiado' },
  'Este navegador no pudo abrir el mapa. Las cifras de al lado sí funcionan.': { en: 'This browser could not open the map. The figures beside it still work.', pt: 'Este navegador não conseguiu abrir o mapa. Os números ao lado funcionam.' },
  'Cómo se hizo y qué no dice': { en: 'How it was made and what it does not say', pt: 'Como foi feito e o que não diz' },
  'No es un pronóstico': { en: 'It is not a forecast', pt: 'Não é uma previsão' },
  'Muestra hasta dónde llegó el agua en seis temporadas de La Niña, y pone encima la gente, los colegios y las vías de hoy. No dice cuándo ni dónde se va a inundar, y desde entonces se han hecho obras que pueden cambiar el resultado.': {
    en: 'It shows how far the water reached in six La Niña seasons, with today’s people, schools and roads on top. It does not say when or where it will flood, and works built since then may change the outcome.',
    pt: 'Mostra até onde a água chegou em seis temporadas de La Niña, com as pessoas, as escolas e as vias de hoje por cima. Não diz quando nem onde vai inundar, e desde então foram feitas obras que podem mudar o resultado.' },
  'No sirve para decidir sobre una casa o un lote': { en: 'Do not use it to decide about a house or a plot', pt: 'Não serve para decidir sobre uma casa ou um terreno' },
  'El IDEAM dibujó el agua a escala 1:100.000 con imágenes de satélite: el borde puede estar corrido unos 50 metros. Para eso están los estudios de riesgo de tu alcaldía y de la CVC.': {
    en: 'IDEAM drew the water at 1:100,000 scale from satellite images: the edge may be off by about 50 metres. For that, use the risk studies from your town hall and CVC, the regional environmental authority.',
    pt: 'O IDEAM desenhou a água na escala 1:100.000 com imagens de satélite: a borda pode estar deslocada uns 50 metros. Para isso existem os estudos de risco da sua prefeitura e da CVC, a autoridade ambiental regional.' },
  'Las cifras tienen margen': { en: 'The figures have a margin', pt: 'Os números têm margem' },
  'En la tierra que se inundó en 2011 viven hoy unas {n} personas. Si el borde estuviera corrido 50 metros, serían entre {a} y {b}.': {
    en: 'About {n} people live today on the land that flooded in 2011. If the edge were off by 50 metres, it would be between {a} and {b}.',
    pt: 'Na terra que inundou em 2011 vivem hoje umas {n} pessoas. Se a borda estivesse deslocada 50 metros, seriam entre {a} e {b}.' },
  'Una vía se cierra solo si entra en el agua más de 50 metros. Con ese margen, el viaje se complica para {n} personas; con 25 y con 100 metros serían {b} y {a}. El resultado depende de unas pocas vías clave.': {
    en: 'A road is closed only if it goes more than 50 metres into the water. With that margin the trip gets harder for {n} people; with 25 and 100 metres it would be {b} and {a}. The result hangs on a few key roads.',
    pt: 'Uma via só é fechada se entrar mais de 50 metros na água. Com essa margem, a viagem se complica para {n} pessoas; com 25 e 100 metros seriam {b} e {a}. O resultado depende de poucas vias-chave.' },
  'Buenaventura va aparte': { en: 'Buenaventura is kept apart', pt: 'Buenaventura fica à parte' },
  'En el Pacífico el satélite ve la marea y los esteros, y no distingue eso de una inundación. Por eso las cifras del departamento no la suman. Puedes elegirla en la lista para ver las suyas.': {
    en: 'On the Pacific coast the satellite sees tides and mangrove channels and cannot tell them from a flood. That is why the department totals leave it out. You can pick it in the list to see its own figures.',
    pt: 'No Pacífico o satélite vê a maré e os canais de mangue, e não distingue isso de uma inundação. Por isso os totais do departamento não a somam. Você pode escolhê-la na lista para ver os números dela.' },
  'El camino al hospital': { en: 'The road to the hospital', pt: 'O caminho ao hospital' },
  'Es el tiempo en carro, sin trancones, hasta el hospital o la clínica con urgencias más cercano de 69 ubicados en el departamento. Si el agua cubre una vía, se da por cerrada; los puentes siguen abiertos. No cuenta hospitales de departamentos vecinos.': {
    en: 'It is the driving time, with no traffic, to the nearest of 69 located hospitals and clinics with an emergency room in the department. If water covers a road, it is taken as closed; bridges stay open. Hospitals in neighbouring departments are not counted.',
    pt: 'É o tempo de carro, sem trânsito, até o mais próximo de 69 hospitais e clínicas com pronto-socorro localizados no departamento. Se a água cobre uma via, ela é considerada fechada; as pontes continuam abertas. Hospitais de departamentos vizinhos não contam.' },
  'De dónde salen los datos': { en: 'Where the data comes from', pt: 'De onde vêm os dados' },
  'áreas afectadas por inundación en 1988, 2000, 2011, 2012, 2016 y 2020-2022, y línea base de agua de 2001.': { en: 'flood-affected areas in 1988, 2000, 2011, 2012, 2016 and 2020-2022, and the 2001 water baseline.', pt: 'áreas afetadas por inundação em 1988, 2000, 2011, 2012, 2016 e 2020-2022, e linha de base de água de 2001.' },
  'límites municipales de 2024 y directorio de sedes educativas.': { en: '2024 municipal boundaries and the school directory.', pt: 'limites municipais de 2024 e diretório de escolas.' },
  'hospitales con urgencias, con corte a 2022.': { en: 'hospitals with an emergency room, as of 2022.', pt: 'hospitais com pronto-socorro, com dados até 2022.' },
  'vías y ubicación de los hospitales, bajo licencia ODbL.': { en: 'roads and hospital locations, under the ODbL licence.', pt: 'vias e localização dos hospitais, sob a licença ODbL.' },
  'población estimada para 2025 en celdas de 100 metros.': { en: 'estimated 2025 population in 100-metre cells.', pt: 'população estimada para 2025 em células de 100 metros.' },
  'El método completo, con las pruebas': { en: 'The full method, with the tests', pt: 'O método completo, com os testes' },
};

const pedido = new URLSearchParams(globalThis.location?.search ?? '').get('lang');
const leer = () => { try { return localStorage.getItem('creciente-idioma'); } catch { return null; } };
const valido = l => (['es', 'en', 'pt'].includes(l) ? l : null);
let idioma = valido(pedido) ?? valido(leer()) ?? valido((globalThis.navigator?.language ?? 'es').slice(0, 2)) ?? 'en';

export const actual = () => idioma;
export function cambiar(nuevo) {
  idioma = valido(nuevo) ?? 'es';
  try { localStorage.setItem('creciente-idioma', idioma); } catch { /* navegación privada */ }
}
export function t(clave, datos = {}) {
  const texto = idioma === 'es' ? clave : TEXTOS[clave]?.[idioma] ?? clave;
  return texto.replace(/\{(\w+)\}/g, (_, k) => datos[k] ?? '');
}
export const cifra = (n, decimales = 0) =>
  new Intl.NumberFormat({ es: 'es-CO', en: 'en-US', pt: 'pt-BR' }[idioma], { maximumFractionDigits: decimales }).format(n);
/** Redondea a dos cifras: con un margen tan ancho, «17.480 personas» prometería una exactitud que no hay. */
export const cerca = n => { if (n < 100) return cifra(Math.round(n)); const p = 10 ** (Math.floor(Math.log10(n)) - 1); return cifra(Math.round(n / p) * p); };
