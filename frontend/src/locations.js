export const cities="Ahmedabad|Bengaluru|Bhopal|Bhubaneswar|Chandigarh|Chennai|Coimbatore|Delhi|Faridabad|Ghaziabad|Gurugram|Hyderabad|Indore|Jaipur|Kochi|Kolkata|Lucknow|Mangaluru|Mumbai|Mysuru|Nagpur|Navi Mumbai|Noida|Patna|Pune|Surat|Thane|Thiruvananthapuram|Vadodara|Visakhapatnam".split("|")
export function cityName(raw){
 const name=(raw||"").trim()
 return ({bangalore:"Bengaluru",gurgaon:"Gurugram",mysore:"Mysuru"})[name.toLowerCase()]||cities.find(x=>x.toLowerCase()===name.toLowerCase())||name
}
export function locations(values){return [...new Set([...cities,...values.map(cityName).filter(Boolean)])].sort()}
