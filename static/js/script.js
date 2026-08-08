function loadBrand(brandName){
    fetch("/get_accessories/" + brandName)
    .then(response => response.json())
    .then(data => {

        let html = "<table border='1'>";
        html += "<tr><th>Accessory</th><th>Price</th><th>Stock</th></tr>";

        if(data.length === 0){
            html += "<tr><td colspan='3'>No accessories available</td></tr>";
        }

        data.forEach(item=>{
            html += `<tr>
                        <td>${item.accessory}</td>
                        <td>₹${item.price}</td>
                        <td>${item.quantity}</td>
                     </tr>`;
        });

        html += "</table>";

        document.getElementById("brandData").innerHTML = html;
    })
    .catch(error => {
        console.error("Error loading accessories:", error);
    });
}
