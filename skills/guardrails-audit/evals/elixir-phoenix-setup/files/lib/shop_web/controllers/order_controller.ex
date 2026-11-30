defmodule ShopWeb.OrderController do
  use ShopWeb, :controller
  # TODO: move query into context
  def show(conn, %{"id" => id}) do
    order = Shop.Repo.get!(Shop.Order, id)
    json(conn, order)
  end
end
