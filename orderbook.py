import numpy as np
from sortedcontainers import SortedList, SortedDict
from uuid import uuid6
from enum import Enum
import pandas as pd
import bisect

class Orderbook:
    def __init__(self, tick_size):
        self.orders = SortedList([])
        self.tick_size = tick_size
        self.id = uuid6()
        
    def add_limit_order(self, time, type, size, side, price):
        id = 1
                
        if len(self.orders) > 0:
            id = self.orders[-1].id + 1
        
        price = round(price, self.tick_size)
        
        order = LimitOrder(id, time, type, size, side, price, OrderStatus.PENDING)
        
        self.orders.add(order)

        return order
    
    def add_market_order(self, time, type, size, side):
        id = 1
        
        if len(self.orders) > 0:
            id = self.orders[-1].id + 1
        
        order = MarketOrder(id, time, type, size, side, None, OrderStatus.PENDING)
        
        self.orders.add(order)

        return order
    
    def get_order(self, id):
            idx = bisect.bisect_left(self.orders, id, key = lambda x: x.id)
    
            return self.orders[idx]

    def cancel_order(self, id):
        idx = bisect.bisect_left(self.orders, id, key = lambda x: x.id)
        
        if idx < len(self.orders) and self.orders[idx].id == id:
            self.orders[idx].cancel()
            return True
        else:
            print(f"Order {id} not found in orderbook.")
            return False
            
    def best_bid(self):
        result = max((x for x in self.orders if x.side == OrderSide.BUY and x.price is not None), key = lambda p: p.price, default=None)
        
        return result
    
    def best_ask(self):
        result = min((x for x in self.orders if x.side == OrderSide.SELL and x.price is not None), key = lambda p: p.price, default=None)
                
        return result
        
    def mid_price(self):
        return 0.5 * (self.best_bid() + self.best_ask())
    
    def spread(self):
        return self.best_ask() - self.best_bid()
    
    def depth(self):
        bid_dict = SortedDict({})
        ask_dict = SortedDict({})
        
        bids = [x for x in self.orders if x.side == OrderSide.BUY]
        asks = [x for x in self.orders if x.side == OrderSide.SELL]
        
        for order in bids:
            if order.price in bid_dict:
                bid_dict[order.price] += 1
            else:
                bid_dict[order.price] = 1
                
        for order in asks:
            if order.price in ask_dict:
                ask_dict[order.price] += 1
            else:
                ask_dict[order.price] = 1
                
        return bid_dict, ask_dict
    
    def export_to_csv(self, filename):
        data = []
        for order in self.orders:
            data.append({
                'id': order.id,
                'timestamp': order.timestamp,
                'type': order.type.name,
                'size': order.size,
                'side': order.side.name,
                'price': order.price,
                'status': order.status.name
            })
        
        df = pd.DataFrame(data)
        df.to_csv(filename, index=False)
        
class Order:
    def __init__(self, id: int, timestamp: float, type: OrderType, size: int, side: OrderSide, price: float, status: OrderStatus):
        self.id = id
        self.timestamp = timestamp
        self.type = type
        self.size = size
        self.side = side
        self.price = price
        self.status = status
        
    def __lt__(self, other):
        return self.timestamp < other.timestamp
        
    def execute(self):
        self.status = OrderStatus.EXECUTED
        
    def cancel(self):
        self.status = OrderStatus.CANCELLED
        
    def is_active(self):
        return self.status == OrderStatus.PENDING
        
class LimitOrder(Order):
    def __init__(self, id, timestamp, type, size, side, price, status):
        super().__init__(id, timestamp, type, size, side, price, status)
        
class MarketOrder(Order):
    def __init__(self, id, timestamp, type, size, side, price, status):
        super().__init__(id, timestamp, type, size, side, price, status)
        
class OrderStatus(Enum):
    FAILED = 0
    CANCELLED = 1
    PENDING = 2
    EXECUTED = 3
    
class OrderSide(Enum):
    BUY = 0
    SELL = 1
    
class OrderType(Enum):
    LIMIT = 0
    MARKET = 1