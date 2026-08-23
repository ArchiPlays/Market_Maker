import numpy as np
import matplotlib.pyplot as plt
import orderbook as ob

class PriceSimulator:
    def __init__(self):
        pass
    
    def simulate_path(self, S_0: float, mu: float, sigma: float, T: float, dt: float):
        current_price = S_0
        
        prices = []
        t = np.linspace(0, T, int(round(T / dt)) + 1)
        
        for i in range(len(t)):
            dW_t = np.random.normal(0, np.sqrt(dt))
            
            dS_t = mu * current_price * dt + sigma * current_price * dW_t
            current_price += dS_t
            prices.append(current_price)
            
        return t, prices

class OrderFlowSimulator:
    def __init__(self):
        pass
    
    def simulate_single_event(self, S_t, t_ev, d, type):
        size = self.__simulate_order_size()
        side = self.__simulate_side()
        
        if type == ob.OrderType.LIMIT:
            price = S_t
            
            if side == ob.OrderSide.BUY:
                price = S_t - d
            else:
                price = S_t + d
            
            order = ob.Order(None, t_ev, type, size, side, price, ob.OrderStatus.PENDING)
                
            return order

        order = ob.Order(None, t_ev, type, size, side, None, ob.OrderStatus.PENDING)
                        
        return order
    
    def __simulate_order_size(self, mu = 1):
        size = np.random.poisson(mu)
        
        while size <= 0:
            size = np.random.poisson(mu)
        
        return size
    
    def simulate_delay(self, intensity_0, kappa, d):
        if d is None:
            return np.random.exponential(1/intensity_0)
                
        intensity = intensity_0 * np.exp(-(kappa * d))
        
        tau = np.random.exponential(1 / intensity)
        
        return tau
    
    def simulate_distance(self, S_t, scale = 0.005):
        d_rel = np.random.exponential(scale)
        
        while d_rel <= 0:
            d_rel = np.random.exponential(scale)
        return d_rel * S_t
    
    def __simulate_side(self):
        return np.random.choice([ob.OrderSide.BUY, ob.OrderSide.SELL])
    
    def simulate_type(self):
        return np.random.choice([ob.OrderType.LIMIT, ob.OrderType.MARKET])
        
class MarketSimulator:
    def __init__(self, S_0, mu, sigma, kappa, intensity_0):
        self.S_0 = S_0
        self.mu = mu
        self.sigma = sigma
        self.kappa = kappa
        self.intensity_0 = intensity_0
        
        pass
    
    def run(self, T, N):
        t = 0
        S = self.S_0
        
        ofs = OrderFlowSimulator()
        ps = PriceSimulator()
        orderbook = ob.Orderbook(2)
        
        times, prices = ps.simulate_path(self.S_0, self.mu, self.sigma, T, T / N)
        
        while t < T: 
            type = ofs.simulate_type()
            
            tau = 0
            d = None
            
            if type == ob.OrderType.LIMIT:
                d = ofs.simulate_distance(S)
                tau = ofs.simulate_delay(self.intensity_0, self.kappa, d)
            else:
                tau = ofs.simulate_delay(self.intensity_0, self.kappa, None)
                
            t_ev = t + tau
            
            if t_ev > T: 
                break
            
            closest_idx = np.searchsorted(times, t_ev) - 1
            
            if closest_idx == len(times) - 1:
                closest_idx -= 1
                
            t_k = times[closest_idx]
            t_kp1 = times[closest_idx + 1]
                
            S_k = prices[closest_idx]
            S_kp1 = prices[closest_idx + 1]
            
            if t_kp1 == t_k:
                S = S_k
            else:
                S = S_k + (t_ev - t_k)/(t_kp1 - t_k) * (S_kp1-S_k)
                
            order = ofs.simulate_single_event(S, t_ev, d, type)
            
            if type == ob.OrderType.LIMIT:
                orderbook.add_limit_order(t_ev, type, order.size, order.side, order.price)
            else:
                orderbook.add_market_order(t_ev, order.type, order.size, order.side)
            
            t = t_ev

        return orderbook, times, prices

def run_test():
    S_0 = 100.0
    mu = 0.05
    sigma = 0.2
    kappa = 1.0
    intensity_0 = 10.0

    T = 10.0
    N = 1000

    ms = MarketSimulator(S_0, mu, sigma, kappa, intensity_0)
    book, times, prices = ms.run(T, N)

    print("Orderbook contents:")
    for i in range(10):
        order = book.orders[i]
        print(f"ID: {order.id}, Timestamp: {order.timestamp}, Type: {order.type}, Size: {order.size}, Side: {order.side}, Price: {order.price}, Status: {order.status}")
        
    print(f"Best bid: {book.best_bid().price if book.best_bid() else None}")
    print(f"Best ask: {book.best_ask().price if book.best_ask() else None}")

    buy_times = [order.timestamp for order in book.orders if order.side == ob.OrderSide.BUY]
    sell_times = [order.timestamp for order in book.orders if order.side == ob.OrderSide.SELL]

    buy_prices = [order.price for order in book.orders if order.side == ob.OrderSide.BUY]
    sell_prices = [order.price for order in book.orders if order.side == ob.OrderSide.SELL]
    
    # export the orderbook to a CSV file
    book.export_to_csv('orderbook.csv')

    plt.plot(times, prices, label='Price Path')

    plt.scatter(buy_times, buy_prices, color='green', marker='^', label='Buy Orders')
    plt.scatter(sell_times, sell_prices, color='red', marker='v', label='Sell Orders')

    plt.xlabel('Time')
    plt.ylabel('Price')

    plt.title('Simulated Price Path with Order Events')
    plt.legend()
    plt.show()
    
run_test()