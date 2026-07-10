import xml.etree.ElementTree as ET
from app.schemas.request import OrderRequest


def json_to_xml(order: OrderRequest) -> str:
    """
    Преобразует Pydantic-схему заказа (OrderRequest) в XML-строку,
    понятную для 1С. Использует стандартный xml.etree.ElementTree.
    """
    root = ET.Element("Order")
    ET.SubElement(root, "Number").text = order.order_number
    ET.SubElement(root, "CustomerName").text = order.customer_name
    items_elem = ET.SubElement(root, "Items")
    for item in order.items:
        item_elem = ET.SubElement(items_elem, "Item")
        ET.SubElement(item_elem, "ProductCode").text = item.product_code
        ET.SubElement(item_elem, "Quantity").text = str(item.quantity)
        ET.SubElement(item_elem, "Price").text = str(item.price)
    ET.SubElement(root, "Total").text = str(order.total)
    return ET.tostring(root, encoding="unicode")
