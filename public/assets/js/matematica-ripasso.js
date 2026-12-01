(() => {
  const slider = document.getElementById('angle');
  const output = document.getElementById('angle-value');
  const svg = document.getElementById('unit-circle');
  if (!slider || !output || !svg) return;

  const ns = 'http://www.w3.org/2000/svg';
  const el = (tag, attrs = {}, content = '') => {
    const node = document.createElementNS(ns, tag);
    Object.entries(attrs).forEach(([key, value]) => node.setAttribute(key, value));
    if (content) node.textContent = content;
    return node;
  };
  const fmt = n => (Math.abs(n) < 0.0005 ? 0 : n).toFixed(3).replace('.', ',');
  const angleName = deg => {
    const names = {0:'0',30:'π/6',45:'π/4',60:'π/3',90:'π/2',120:'2π/3',135:'3π/4',150:'5π/6',180:'π',210:'7π/6',225:'5π/4',240:'4π/3',270:'3π/2',300:'5π/3',315:'7π/4',330:'11π/6',360:'2π'};
    return names[deg] || `${deg}°`;
  };
  const draw = () => {
    const deg = Number(slider.value);
    const rad = deg * Math.PI / 180;
    const cx = 220, cy = 150, r = 105;
    const px = cx + r * Math.cos(rad), py = cy - r * Math.sin(rad);
    const x = Math.cos(rad), y = Math.sin(rad);
    output.textContent = `${deg}° = ${angleName(deg)}`;
    svg.replaceChildren();
    svg.append(
      el('line', {x1:48,y1:cy,x2:392,y2:cy,class:'gridline'}),
      el('line', {x1:cx,y1:22,x2:cx,y2:278,class:'gridline'}),
      el('circle', {cx,cy,r,class:'circ'}),
      el('line', {x1:cx,y1:cy,x2:px,y2:py,class:'radius'}),
      el('line', {x1:px,y1:py,x2:px,y2:cy,class:'proj'}),
      el('line', {x1:px,y1:py,x2:cx,y2:py,class:'proj'}),
      el('path', {d:`M ${cx+48} ${cy} A 48 48 0 0 0 ${cx+48*Math.cos(rad)} ${cy-48*Math.sin(rad)}`,class:'arc'}),
      el('circle', {cx,cy,r:3.5,class:'origin'}),
      el('circle', {cx:px,cy:py,r:6,class:'dot'}),
      el('text', {x:cx+115,y:cy-8}, '1'),
      el('text', {x:cx-14,y:cy-112}, '1'),
      el('text', {x:Math.min(366,Math.max(54,px+(x>=0?9:-72))),y:Math.min(267,Math.max(31,py+(y>=0?-12:22)))}, `(${fmt(x)}; ${fmt(y)})`),
      el('text', {x:x>0.55?px-132:px+7,y:cy+19}, `cos α = ${fmt(x)}`),
      el('text', {x:cx+9,y:Math.min(272,Math.max(34,py-9))}, `sin α = ${fmt(y)}`),
      el('text', {x:cx+55,y:cy-13}, 'α')
    );
  };
  slider.addEventListener('input', draw);
  draw();
})();
