//CRAWL TỪ ĐIỂN NGÔN NGỮ KÝ HIỆU, PHẦN LIỆT KÊ TỪ A..Z
//link demo: https://tudienngonngukyhieu.com/tu-ngu-theo-bang-chu-cai?char=a
try {                                                       //có đặt bẫy lỗi để debug
    if (typeof String.prototype.trim !== 'function') {      //nếu String chưa có hàm trim (vì IE ko có)
        String.prototype.trim = function () {               //thì thêm hàm trim
            return this.replace(/^\s+|\s+$/g, '');          //là thay thế space ở đầu và đuôi thành ''
        }                                                   //kết thúc định nghĩa hàm
    }                                                       //kết thúc việc thêm hàm trim
    //NỘI DUNG DATA CẦN CRAWL Ở TRONG div.list-group. crawl ở link khác thì đoạn code dưới ko làm việc.
    var div,                                                //biến div sẽ trỏ tới vùng dữ liệu
        found = false,                                      //ban đầu chưa thấy
        divs = document.getElementsByTagName('div');        //khai báo a trỏ tới các div
    for (var i = 0; i < divs.length; i++) {                 //duyệt hết các div trong mảng
        if (divs[i].className == 'list-group') {            //nếu tới div đúng class cần tìm
            found = true;                                   //đánh dấu tìm thấy
            div = divs[i];                                  //đây là cái div cần tìm
            break;                                          //tìm thấy div rồi, thoát for
        }                                                   //duyệt xong 1 div
    }                                                       //---duyệt xong mọi div trong divs
    if (found) {                                            //nếu tìm thấy nhau
        var links = div.getElementsByTagName('a');          //Lấy các link a, mỗi link là 1 từ sẽ crawl
        for (var i = 0; i < links.length; i++) {            //duyệt từng phần tử trong tập links
            var link = links[i];                            //đây là 1 link
            var h3 = link.getElementsByTagName('h3');       //cái dic nằm trong h3 của link này
            var dic = h3[0].innerText;                      //tập h3 chỉ có 1 cái, nên dic ở h3[0]
            var spans = link.getElementsByTagName('span');  //các thuộc tính nằm trong các span
            var array_properties = [];                      //mảng chứa các thuộc tính
            for (var j = 0; j < spans.length; j++) {        //duyệt từng span trong tập span
                var span = spans[j];                        //đây là 1 span
                var property = span.innerText.trim();       //Lấy thông tin trong 1 span
                if (property != '')                         //nếu thuộc tính này khác rỗng
                    array_properties.push(property);        //thì đẩy vào mảng
            }                                               //---duyệt xong 1 span, về for j duyệt span tiếp
            var properties = array_properties.join(', ');   //join các thuộc tính lại với nhau thành 1 chuỗi.
            var result = dic + ': ' + properties;           //kết quả xử lý 1 từ
            window.external.CALL_BACK(result);              //gắn vào thông điệp tổng
        }                                                   //---duyệt xong 1 link, về for i duyệt link tiếp
    } else {                                                //nếu ko tìm thấy DIV
        var result = 'KHÔNG TÌM THẤY div.list-group';       //thì báo lỗi ko tìm thấy DIV
        window.external.CALL_BACK(result);                  //chuyển về c#
    }                                                       //-----------------------------------
} catch (e) {                                               //Lỗi nếu có thì tóm cổ vào trong biến e
    var result = 'ERROR: ' + e.message;                     //lấy nội dung lỗi show ra c# để hiệu chỉnh js
    window.external.CALL_BACK(result);                      //chuyển về c# 
}