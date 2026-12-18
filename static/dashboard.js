(()=>{
 const dashboard=document.getElementById("growthChart");
 const detail=document.getElementById("metricChart");
 if(!window.Chart)return;
 if(dashboard){
  const data=JSON.parse(document.getElementById("dashboard-data").textContent);
  new Chart(dashboard,{type:"line",data:{labels:data.labels,datasets:[
   {label:"Visiteurs",data:data.series.map(x=>x.visitors),borderColor:"#2563eb",backgroundColor:"rgba(37,99,235,.08)",fill:true,tension:.35},
   {label:"Utilisateurs inscrits",data:data.series.map(x=>x.users),borderColor:"#16a36a",tension:.35}
  ]},options:{responsive:true,interaction:{mode:"index",intersect:false},plugins:{legend:{position:"bottom"}},scales:{y:{beginAtZero:true,ticks:{precision:0}}}}});
 }
 if(detail){
  const data=JSON.parse(document.getElementById("metric-chart-data").textContent);
  new Chart(detail,{type:"line",data,options:{responsive:true,interaction:{mode:"index",intersect:false},plugins:{legend:{position:"bottom"}},scales:{y:{beginAtZero:true,ticks:{precision:0}}}}});
 }
})();